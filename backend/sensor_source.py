import glob
import json
import math
import random
import threading
import time
from collections import deque

from . import config, plant_status


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _pick(data, names):
    for n in names:
        if n in data:
            return _num(data[n])
    return None


def _bool(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    n = _num(v)
    return None if n is None else n != 0


def normalize(data, now=None):
    """يحوّل رسالة type=sensors إلى قراءة موحّدة. القيم الغائبة = None (مش أصفار)."""
    if not isinstance(data, dict):
        return None
    a = config.KEY_ALIASES
    dist = data.get("dist")
    if isinstance(dist, list):
        dist = [_num(x) for x in dist]
    else:
        dist = None
    reading = {
        "ts": time.time() if now is None else now,
        "ldr": {k: _pick(data, a[k]) for k in plant_status.LDR_KEYS},
        "soil_raw": _pick(data, a["soil_raw"]),
        "temperature": _pick(data, a["temperature"]),
        "humidity": _pick(data, a["humidity"]),
        "pressure": _pick(data, a["pressure"]),
        "battery_v": _pick(data, a["battery_v"]),
        "water_ok": _bool(data.get("water_ok")),
        "pump": _bool(data.get("pump")),
        "cliff": _bool(data.get("cliff")),
        "dist": dist,
    }
    has_any = (any(v is not None for v in reading["ldr"].values())
               or any(reading[k] is not None for k in ("soil_raw", "temperature", "humidity")))
    return reading if has_any else None


def parse_line(line, now=None):
    """يرجّع (kind, payload) حيث kind = sensors | ack | event | None"""
    line = line.strip()
    if not line.startswith("{"):
        return None, None
    try:
        d = json.loads(line)
    except ValueError:
        return None, None
    if not isinstance(d, dict):
        return None, None
    t = d.get("type", "sensors")  # توافق مع الصيغة القديمة بدون type
    if t == "sensors":
        r = normalize(d, now)
        return ("sensors", r) if r else (None, None)
    if t == "ack":
        return "ack", {"cmd": str(d.get("cmd", "")), "ok": bool(d.get("ok")), "detail": str(d.get("detail", ""))}
    if t == "event":
        return "event", {"name": str(d.get("name", "")), "detail": str(d.get("detail", ""))}
    return None, None


class BaseSource:
    mode = "base"

    def start(self): pass
    def latest(self): return None
    def connected(self): return False
    def info(self): return {"mode": self.mode}
    def set_event_callback(self, cb): pass
    def send_command(self, cmd, timeout=None):
        return {"ok": False, "detail": "no_serial"}


class MockSource(BaseSource):
    mode = "mock"

    def __init__(self):
        self.scene = "normal"
        self._soil = 58.0
        self._light = [68.0, 62.0, 52.0, 55.0]
        self._temp, self._hum, self._pressure = 24.2, 54.0, 1012.5
        self._water_ok = True
        self._ts = time.time()
        self._cb = None

    def set_event_callback(self, cb): self._cb = cb

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while True:
            self._soil = max(10.0, min(95.0, self._soil - 0.15 + random.uniform(-0.1, 0.1)))
            self._temp = max(15.0, min(35.0, self._temp + random.uniform(-0.2, 0.2)))
            self._hum = max(25.0, min(85.0, self._hum + random.uniform(-0.4, 0.4)))
            self._light = [max(5.0, min(95.0, v + random.uniform(-1.5, 1.5))) for v in self._light]
            self._ts = time.time()
            time.sleep(2.0)

    def set_scene(self, scene):
        if scene == "thirsty": self._soil = 25.0
        elif scene == "hot": self._temp = 33.0
        elif scene == "dark": self._light = [15.0, 12.0, 10.0, 14.0]
        elif scene == "empty_tank": self._water_ok = False
        elif scene == "normal":
            self._soil, self._temp, self._water_ok = 62.0, 24.0, True
            self._light = [68.0, 62.0, 52.0, 55.0]
        else:
            raise ValueError("Unknown scene")
        self.scene = scene
        self._ts = time.time()

    def send_command(self, cmd, timeout=None):
        if cmd == "WATER":
            if not self._water_ok:
                return {"ok": False, "detail": "tank_empty"}
            self._soil = min(90.0, self._soil + 22.0)
            return {"ok": True, "detail": "mock_pumped"}
        if cmd == "LIGHT_SEEK":
            self._light = [min(85.0, v + 20.0) for v in self._light]
            return {"ok": True, "detail": "mock_started"}
        return {"ok": True, "detail": "mock"}

    def latest(self):
        raw = {k: plant_status.light_raw_from_percent(self._light[i]) for i, k in enumerate(plant_status.LDR_KEYS)}
        return {"ts": time.time(), "ldr": raw, "soil_raw": plant_status.soil_raw_from_percent(self._soil),
                "temperature": round(self._temp, 1), "humidity": round(self._hum, 1),
                "pressure": round(self._pressure, 1), "battery_v": 7.7, "water_ok": self._water_ok,
                "pump": False, "cliff": False, "dist": [120.0, 95.0, 200.0]}

    def connected(self): return True
    def info(self): return {"mode": self.mode, "scene": self.scene}


class SerialSource(BaseSource):
    mode = "serial"

    def __init__(self):
        self._latest = None
        self._ser = None
        self._port = config.SERIAL_PORT
        self._wlock = threading.Lock()      # قفل الكتابة
        self._cmd_lock = threading.Lock()   # أمر واحد بالمرة (انتظار ACK)
        self._cond = threading.Condition()
        self._acks = deque(maxlen=20)
        self._cb = None
        self.last_rx = None

    def set_event_callback(self, cb): self._cb = cb

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()
        threading.Thread(target=self._heartbeat, daemon=True).start()

    def _find_port(self):
        if self._port:
            return self._port
        ports = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
        return ports[0] if ports else None

    def _write(self, text):
        with self._wlock:
            ser = self._ser
            if ser is None or not getattr(ser, "is_open", False):
                return False
            try:
                ser.write(text.encode("utf-8"))
                return True
            except Exception:
                return False

    def _heartbeat(self):
        while True:
            time.sleep(config.HEARTBEAT_EVERY_SEC)
            self._write("PING\n")

    def _loop(self):
        import serial
        while True:
            port = self._find_port()
            if not port:
                time.sleep(2.0)
                continue
            try:
                with serial.Serial(port, config.SERIAL_BAUD, timeout=2) as ser:
                    time.sleep(config.SERIAL_BOOT_WAIT)  # reset الأردوينو
                    ser.reset_input_buffer()
                    self._ser = ser
                    while True:
                        raw = ser.readline().decode("utf-8", errors="ignore")
                        kind, payload = parse_line(raw)
                        if kind is None:
                            continue
                        self.last_rx = time.time()
                        if kind == "sensors":
                            self._latest = payload
                        elif kind == "ack":
                            with self._cond:
                                self._acks.append((time.time(), payload))
                                self._cond.notify_all()
                        elif kind == "event" and self._cb:
                            try:
                                self._cb(payload)
                            except Exception:
                                pass
            except Exception:
                pass
            finally:
                self._ser = None
            time.sleep(2.0)

    def send_command(self, cmd, timeout=None):
        """يرسل الأمر وينتظر ACK حقيقي. يرجّع {ok, detail}. detail: no_serial | timeout | (من الأردوينو)"""
        timeout = config.ACK_TIMEOUT_SEC if timeout is None else timeout
        with self._cmd_lock:
            if self._ser is None:
                return {"ok": False, "detail": "no_serial"}
            t0 = time.time()
            if not self._write(f"{cmd}\n"):
                return {"ok": False, "detail": "no_serial"}
            deadline = t0 + timeout
            with self._cond:
                while True:
                    for ts, ack in reversed(self._acks):
                        if ts >= t0 and ack["cmd"] == cmd:
                            return {"ok": ack["ok"], "detail": ack["detail"]}
                    left = deadline - time.time()
                    if left <= 0:
                        return {"ok": False, "detail": "timeout"}
                    self._cond.wait(left)

    def latest(self): return self._latest

    def connected(self):
        return self._latest is not None and (time.time() - self._latest["ts"]) <= config.STALE_AFTER_SEC

    def info(self):
        return {"mode": self.mode, "port": self._find_port(), "serial_open": self._ser is not None,
                "last_rx_age": None if self.last_rx is None else round(time.time() - self.last_rx, 1)}


def make_source():
    return SerialSource() if config.MODE.lower() == "serial" else MockSource()