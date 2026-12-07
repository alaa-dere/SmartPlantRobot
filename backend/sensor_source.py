import glob
import json
import math
import random
import threading
import time
from . import config, plant_status

def _pick(data, names):
    for name in names:
        if name in data:
            try:
                value = float(data[name])
            except (TypeError, ValueError):
                return None
            return value if math.isfinite(value) else None
    return None

def normalize(data, now=None):
    if not isinstance(data, dict):
        return None
    alias = config.KEY_ALIASES
    reading = {
        "ts": time.time() if now is None else now,
        "ldr": {k: _pick(data, alias[k]) for k in plant_status.LDR_KEYS},
        "soil_raw": _pick(data, alias["soil_raw"]),
        "temperature": _pick(data, alias["temperature"]),
        "humidity": _pick(data, alias["humidity"]),
        "pressure": _pick(data, alias["pressure"]),
    }
    has_any = any(v is not None for v in reading["ldr"].values()) or reading["soil_raw"] is not None or reading["temperature"] is not None or reading["humidity"] is not None
    return reading if has_any else None

def parse_line(line, now=None):
    line = line.strip()
    if not line.startswith("{"):
        return None
    try:
        return normalize(json.loads(line), now)
    except ValueError:
        return None

class BaseSource:
    mode = "base"
    def start(self): pass
    def latest(self): return None
    def connected(self): return False
    def info(self): return {"mode": self.mode}
    def send_command(self, cmd): return False

class MockSource(BaseSource):
    mode = "mock"
    def __init__(self):
        self.scene = "normal"
        self._soil = 58.0
        self._light = [68.0, 62.0, 52.0, 55.0]
        self._temp = 24.2
        self._hum = 54.0
        self._pressure = 1012.5
        self._ts = time.time()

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
        if scene == "thirsty":
            self._soil = 25.0
        elif scene == "hot":
            self._temp = 33.0
        elif scene == "dark":
            self._light = [15.0, 12.0, 10.0, 14.0]
        elif scene == "normal":
            self._soil, self._temp, self._light = 62.0, 24.0, [68.0, 62.0, 52.0, 55.0]
        else:
            raise ValueError("Unknown scene")
        self.scene = scene
        self._ts = time.time()

    def send_command(self, cmd):
        if cmd == "WATER":
            self._soil = min(90.0, self._soil + 22.0)
        elif cmd == "LIGHT_SEEK":
            self._light = [min(85.0, v + 20.0) for v in self._light]
        self._ts = time.time()
        return True

    def latest(self):
        ldr_raw = {k: plant_status.light_raw_from_percent(self._light[i]) for i, k in enumerate(plant_status.LDR_KEYS)}
        return {
            "ts": self._ts,
            "ldr": ldr_raw,
            "soil_raw": plant_status.soil_raw_from_percent(self._soil),
            "temperature": round(self._temp, 1),
            "humidity": round(self._hum, 1),
            "pressure": round(self._pressure, 1),
        }

    def connected(self):
        return True

    def info(self):
        return {"mode": self.mode, "scene": self.scene}

class SerialSource(BaseSource):
    mode = "serial"
    def __init__(self):
        self._latest = None
        self._ser = None
        self._port = config.SERIAL_PORT

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _find_port(self):
        if self._port:
            return self._port
        ports = sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
        return ports[0] if ports else None

    def _loop(self):
        import serial
        while True:
            port = self._find_port()
            if not port:
                time.sleep(2.0)
                continue
            try:
                with serial.Serial(port, config.SERIAL_BAUD, timeout=2) as ser:
                    self._ser = ser
                    while True:
                        raw = ser.readline().decode("utf-8", errors="ignore")
                        parsed = parse_line(raw)
                        if parsed:
                            self._latest = parsed
            except Exception:
                self._ser = None
                time.sleep(2.0)

    def send_command(self, cmd):
        if self._ser and getattr(self._ser, "is_open", False):
            try:
                self._ser.write(f"{cmd}\n".encode("utf-8"))
                return True
            except Exception:
                return False
        return False

    def latest(self):
        return self._latest

    def connected(self):
        return self._latest is not None and (time.time() - self._latest["ts"]) <= config.STALE_AFTER_SEC

    def info(self):
        return {"mode": self.mode, "port": self._find_port()}

def make_source():
    return SerialSource() if config.MODE.lower() == "serial" else MockSource()
