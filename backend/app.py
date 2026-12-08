"""Leafy backend. شغّله من جذر المشروع:  python -m backend.app   (بسبب relative imports)"""
import csv
import hmac
import io
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from functools import wraps
from pathlib import Path

from flask import Flask, Response, g, has_request_context, jsonify, request, send_from_directory

from . import auth, config, db, plant_status
from .sensor_source import MockSource, make_source

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    import cv2
except ImportError:
    cv2 = None

try:
    from src.camera.image_analyzer import ImageAnalyzer
except Exception:
    ImageAnalyzer = None

FRONTEND = ROOT / "frontend"
PLANT_IMAGES_DIR = ROOT / "data" / "plant_images"
PLANT_IMAGES_DIR.mkdir(parents=True, exist_ok=True)


class SharedCamera:
    """يدير كاميرا USB (/dev/video0) للبث المباشر والتقاط الصور للتحليل بدون تعارض."""

    def __init__(self, index=0):
        self.index = index
        self._lock = threading.Lock()
        self._cap = None
        self._last_frame = None
        self._last_jpeg = None
        self._last_ts = 0.0
        self._viewers = 0
        self._running = False

    def _open(self):
        if cv2 is None:
            return False
        if self._cap is not None and self._cap.isOpened():
            return True
        cap = cv2.VideoCapture(self.index, cv2.CAP_V4L2)
        if not cap.isOpened():
            cap.release()
            return False
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self._cap = cap
        return True

    def _close(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None

    def _capture_loop(self):
        while self._viewers > 0:
            with self._lock:
                if not self._open():
                    time.sleep(1.0)
                    continue
                ok, frame = self._cap.read()
                if ok and frame is not None:
                    self._last_frame = frame
                    ok_jpg, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                    if ok_jpg:
                        self._last_jpeg = buf.tobytes()
                        self._last_ts = time.time()
            time.sleep(0.06)
        with self._lock:
            self._close()
            self._running = False

    def stream_frames(self):
        with self._lock:
            self._viewers += 1
            if not self._running:
                self._running = True
                threading.Thread(target=self._capture_loop, daemon=True).start()
        try:
            last_sent = 0.0
            while True:
                if self._last_jpeg is not None and self._last_ts > last_sent:
                    last_sent = self._last_ts
                    yield (
                        b"--frame\r\n"
                        b"Content-Type: image/jpeg\r\n\r\n" + self._last_jpeg + b"\r\n"
                    )
                time.sleep(0.05)
        finally:
            with self._lock:
                self._viewers = max(0, self._viewers - 1)

    def grab_frame(self):
        if cv2 is None:
            return None
        if self._last_frame is not None and (time.time() - self._last_ts) < 2.0:
            return self._last_frame.copy()
        with self._lock:
            if not self._open():
                return None
            frame = None
            for _ in range(8):
                ok, img = self._cap.read()
                if ok and img is not None:
                    frame = img
            if self._viewers == 0:
                self._close()
            return frame


def _camera_description(res, lang="en"):
    status = res.get("status")
    if status != "ANALYZED":
        return (
            "لا أرى أوراق نبات خضراء أو صفراء واضحة أمام الكاميرا حالياً."
            if lang == "ar"
            else "No green or yellow plant leaves are clearly visible in front of the camera right now."
        )
    yellow_pct = res.get("yellow_percentage", 0.0)
    if yellow_pct < 10:
        return (
            f"النبتة تبدو بصحة ممتازة وأوراقها خضراء نضرة (نسبة الاصفرار {yellow_pct}% فقط)."
            if lang == "ar"
            else f"The plant looks healthy with lush green leaves (only {yellow_pct}% yellowing detected)."
        )
    if yellow_pct < 30:
        return (
            f"تظهر بداية اصفرار خفيف في بعض الأوراق بنسبة {yellow_pct}%؛ راقب الري والإضاءة."
            if lang == "ar"
            else f"Mild yellowing ({yellow_pct}%) is visible on some leaves; keep an eye on watering and light."
        )
    return (
        f"تنبيه: يوجد اصفرار ملحوظ في الأوراق بنسبة {yellow_pct}% ويحتاج لفحص التربة والإضاءة."
        if lang == "ar"
        else f"Noticeable leaf yellowing ({yellow_pct}%) detected; check soil moisture and lighting."
    )


SETTINGS_SCHEMA = {
    "autoWater": bool, "autoLight": bool, "vacation": bool,
    "water_below": (10, 70), "light_below": (5, 70),
    "quiet_start": (0, 23), "quiet_end": (0, 23), "max_waters_per_day": (1, 8),
}

MSG = {
    "en": {"ok": "Done.", "tank_empty": "The water tank is empty.", "tank_unknown": "I can't tell if there is water.",
           "pump_busy": "The pump is busy.", "cooldown": "I was watered very recently.", "estop": "Emergency stop is active.",
           "offline": "The robot is offline.", "no_serial": "No connection to the Arduino.", "timeout": "The Arduino did not confirm in time.",
           "daily_limit": "Daily watering limit reached.", "stopped": "The robot is stopped.", "battery_low": "Battery is too low to move."},
    "ar": {"ok": "تم.", "tank_empty": "خزان الماء فارغ.", "tank_unknown": "ما بقدر أتأكد من وجود ماء.",
           "pump_busy": "المضخة مشغولة.", "cooldown": "انسقيت قبل شوي.", "estop": "التوقف الطارئ مفعّل.",
           "offline": "الروبوت غير متصل.", "no_serial": "ما في اتصال مع الأردوينو.", "timeout": "الأردوينو ما أكّد التنفيذ بالوقت المناسب.",
           "daily_limit": "وصلنا للحد اليومي للري.", "stopped": "الروبوت متوقف.", "battery_low": "البطارية منخفضة جداً للحركة."},
}


def step(name, key, **data):
    return {"step": name, "key": key, "data": data}


def in_quiet_hours(st, hour=None):
    h = time.localtime().tm_hour if hour is None else hour
    a, b = st["quiet_start"], st["quiet_end"]
    return (h >= a or h < b) if a > b else (a <= h < b)


def create_app(source=None, start_background=True):
    app = Flask(__name__, static_folder=None)
    source = source or make_source()
    db.init(config.DB_PATH)
    app.config["SOURCE"] = source
    camera = SharedCamera(0)
    analyzer = ImageAnalyzer() if ImageAnalyzer is not None else None

    class S:  # حالة مشتركة
        estop = False
        seeking_until = 0.0
        last_light_ts = 0.0
        last_block_log = 0.0
        last_water_ts = db.last_event_ts(("watering_auto", "watering_manual"))
        chat_history = []
        chat_lock = threading.Lock()
        resp_times = deque(maxlen=200)
        rate = defaultdict(deque)

    cmd_lock = threading.Lock()

    # ---------- مساعدات ----------
    def current_reading():
        return source.latest()

    def status_core():
        r = current_reading()
        return plant_status.build_status(r, source.mode, source.connected())

    def robot_mode(st):
        if S.estop: return "stopped"
        if st["vacation"]: return "vacation"
        if time.time() < S.seeking_until: return "seeking"
        if in_quiet_hours(st): return "sleeping"
        return "autonomous"

    def full_status():
        s = status_core()
        st = db.get_settings()
        s["robot"] = {"mode": robot_mode(st), "estop": S.estop, "seeking": time.time() < S.seeking_until}
        s["last_water_ts"] = S.last_water_ts or None
        s["settings"] = st
        return s

    # ---------- الأوامر (نقطة واحدة لكل التنفيذ) ----------
    def run_command(cmd, src, why=None):
        why = why or []
        actor = g.user["username"] if has_request_context() and g.get("user") else None
        now = time.time()
        with cmd_lock:
            if cmd == "STOP":
                S.estop = True            # fail-safe: نفعّله حتى لو الإرسال فشل
                S.seeking_until = 0.0
                res = source.send_command("STOP")
                db.add_event("estop", "user", [], res["detail"], res["ok"], actor=actor)
                return res
            if S.estop:
                return {"ok": False, "detail": "estop"}
            reading = current_reading()
            if not source.connected() or reading is None:
                return {"ok": False, "detail": "offline"}
            st = db.get_settings()

            if cmd == "WATER":
                if reading.get("water_ok") is False:
                    if src != "autonomous":
                        db.add_event("watering_blocked", "safety", why, "tank_empty", False, actor=actor)
                    return {"ok": False, "detail": "tank_empty"}
                if reading.get("water_ok") is None and src == "autonomous":
                    return {"ok": False, "detail": "tank_unknown"}
                if reading.get("pump"):
                    return {"ok": False, "detail": "pump_busy"}
                gap = config.WATER_COOLDOWN_AUTO_SEC if src == "autonomous" else config.WATER_COOLDOWN_MANUAL_SEC
                if now - S.last_water_ts < gap:
                    return {"ok": False, "detail": "cooldown"}
                if src == "autonomous" and db.count_events(("watering_auto",), now - 86400) >= st["max_waters_per_day"]:
                    return {"ok": False, "detail": "daily_limit"}
                soil_before = plant_status.soil_percent(reading.get("soil_raw"))
                res = source.send_command("WATER")
                key = ("watering_auto" if src == "autonomous" else "watering_manual") if res["ok"] else "watering_failed"
                db.add_event(key, src, why, res["detail"], res["ok"], actor=actor)
                if res["ok"]:
                    S.last_water_ts = time.time()
                    threading.Thread(target=verify_watering, args=(soil_before,), daemon=True).start()
                return res

            if cmd == "LIGHT_SEEK":
                bat = plant_status.battery_info(reading.get("battery_v"))
                if bat and bat["percent"] < config.BATTERY_MIN_FOR_MOVE:
                    return {"ok": False, "detail": "battery_low"}
                if reading.get("cliff") and src == "autonomous":
                    return {"ok": False, "detail": "cliff"}
                res = source.send_command("LIGHT_SEEK")
                db.add_event("light_seek_started" if res["ok"] else "light_seek_failed", src, why, res["detail"], res["ok"], actor=actor)
                if res["ok"]:
                    S.seeking_until = time.time() + config.LIGHT_SEEK_MAX_SEC
                    S.last_light_ts = time.time()
                return res
            return {"ok": False, "detail": "unknown_command"}

    def verify_watering(soil_before):
        """Result: هل تحسنت الرطوبة بعد فترة الاستقرار؟ وإلا مشكلة محتملة بالمضخة."""
        time.sleep(config.WATER_SETTLE_SEC)
        r = current_reading()
        after = plant_status.soil_percent(r.get("soil_raw")) if r else None
        if soil_before is None or after is None:
            db.add_event("watering_result", "verification", [], "no_data", False)
            return
        improved = after - soil_before >= config.WATER_MIN_IMPROVE
        db.add_event("watering_result", "verification",
                     [step("result", "soil_change", before=soil_before, after=after)],
                     "improved" if improved else "pump_suspect", improved)

    def result_text(res, lang):
        m = MSG.get(lang, MSG["en"])
        return m["ok"] if res["ok"] else m.get(res["detail"], res["detail"])

    def on_arduino_event(ev):
        db.add_event("arduino_" + ev["name"], "system", [], ev.get("detail", ""), True)
        if ev["name"].startswith("light_seek"):
            S.seeking_until = 0.0

    source.set_event_callback(on_arduino_event)

    # ---------- حلقات الخلفية ----------
    def history_loop():
        n = 0
        while True:
            try:
                if source.connected():
                    s = status_core()
                    m = s["metrics"]
                    v = lambda k: m[k]["value"] if m[k] else None
                    db.add_history({"ts": round(time.time(), 1), "soil": v("soil"), "light": v("light"),
                                    "temperature": v("temperature"), "humidity": v("humidity"),
                                    "pressure": s["pressure"], "wellness": s["wellness"]["score"]})
                n += 1
                if n % 720 == 0:
                    db.prune(config.HISTORY_KEEP_DAYS)
            except Exception:
                pass
            time.sleep(config.HISTORY_EVERY_SEC)

    def autonomous_loop():
        """القرارات التلقائية على الراسبيري: تشتغل حتى لو التطبيق مسكّر."""
        prev = None
        while True:
            time.sleep(config.AUTONOMY_EVERY_SEC)
            try:
                conn = source.connected()
                if prev is not None and conn != prev:
                    db.add_event("serial_connected" if conn else "serial_lost", "system", [], "", conn)
                prev = conn
                if not conn or S.estop:
                    continue
                r = current_reading()
                st = db.get_settings()
                s = status_core()
                soil = s["metrics"]["soil"]["value"] if s["metrics"]["soil"] else None
                light = s["metrics"]["light"]["value"] if s["metrics"]["light"] else None
                now = time.time()
                seeking = now < S.seeking_until

                if (st["autoWater"] or st["vacation"]) and soil is not None and soil < st["water_below"] and not seeking:
                    res = run_command("WATER", "autonomous", [
                        step("observation", "soil_moisture", value=soil, threshold=st["water_below"]),
                        step("safety", "tank_ok"),
                        step("decision", "water_auto"),
                        step("action", "pump_max_3s"),
                    ])
                    if res["detail"] == "tank_empty" and now - S.last_block_log > 1800:
                        S.last_block_log = now
                        db.add_event("watering_blocked", "safety", [step("safety", "tank_empty")], "tank_empty", False)

                if (st["autoLight"] and light is not None and light < st["light_below"] and not seeking
                        and not in_quiet_hours(st) and now - S.last_light_ts > config.LIGHT_COOLDOWN_SEC):
                    S.last_light_ts = now  # نمنع التكرار حتى لو فشل
                    run_command("LIGHT_SEEK", "autonomous", [
                        step("observation", "avg_light", value=light, threshold=st["light_below"]),
                        step("decision", "seek_indirect_light"),
                    ])
            except Exception:
                pass

    if start_background:
        source.start()
        threading.Thread(target=history_loop, daemon=True).start()
        threading.Thread(target=autonomous_loop, daemon=True).start()
        db.add_event("system_started", "system", [], "", True)

    # ---------- أمان + CORS ----------
    def limited(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            q = S.rate[request.remote_addr]
            now = time.time()
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= config.RATE_LIMIT_PER_MIN:
                return jsonify({"ok": False, "detail": "rate_limited"}), 429
            q.append(now)
            return fn(*a, **kw)
        return wrapper

    @app.before_request
    def before():
        g.t0 = time.time()
        if request.method == "OPTIONS":
            return ("", 204)

    @app.after_request
    def after(resp):
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
            resp.headers["Access-Control-Allow-Origin"] = "*"
            resp.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Leafy-Token"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
            S.resp_times.append((time.time() - g.get("t0", time.time())) * 1000)
        return resp

    # ---------- القراءة ----------
    @app.get("/api/health")
    def api_health():
        return jsonify({"ok": True, "mode": source.mode})

    @app.get("/api/status")
    @auth.require("viewer")
    def api_status():
        return jsonify(full_status())

    @app.get("/api/raw")
    @auth.require("viewer")
    def api_raw():
        return jsonify({"reading": current_reading(), "source": source.info(), "connected": source.connected()})

    @app.get("/api/history")
    @auth.require("viewer")
    def api_history():
        minutes = request.args.get("minutes", default=60, type=float)
        since = time.time() - minutes * 60
        pts = db.history(since)
        wanted = request.args.get("metrics")
        if wanted:
            keep = set(wanted.split(",")) | {"t"}
            pts = [{k: v for k, v in p.items() if k in keep} for p in pts]
        water_ts = [e["ts"] for e in db.events(200) if e["text_key"] in ("watering_auto", "watering_manual") and e["ts"] >= since]
        return jsonify({"points": pts, "water_events": water_ts})

    @app.get("/api/events")
    @auth.require("viewer")
    def api_events():
        return jsonify({"events": db.events(request.args.get("limit", default=50, type=int))})

    @app.get("/api/export/csv")
    @auth.require("viewer")
    def api_csv():
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["time", "soil", "light", "temperature", "humidity", "pressure", "wellness"])
        for p in db.history(0, max_points=100000):
            w.writerow([time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(p["t"])), p["soil"], p["light"],
                        p["temperature"], p["humidity"], p["pressure"], p["wellness"]])
        return Response(out.getvalue(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=leafy_history.csv"})

    @app.get("/api/report/weekly")
    @auth.require("viewer")
    def api_weekly():
        since = time.time() - 7 * 86400
        return jsonify({
            "watering_events": db.count_events(("watering_auto", "watering_manual"), since),
            "light_seek_sessions": db.count_events(("light_seek_started",), since),
            "failed_commands": db.count_events(("watering_failed", "light_seek_failed"), since, ok_only=False),
            "pump_suspect": db.count_events(("watering_result",), since, ok_only=False) -
                            db.count_events(("watering_result",), since, ok_only=True),
            "avg_wellness": db.avg_wellness(since),
            "period_days": 7,
        })

    @app.get("/api/diagnostics")
    @auth.require("owner")
    def api_diag():
        def cpu_temp():
            try:
                return round(int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000, 1)
            except Exception:
                return None
        def mem():
            try:
                m = {l.split(":")[0]: int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines()}
                return round((1 - m["MemAvailable"] / m["MemTotal"]) * 100, 1)
            except Exception:
                return None
        def uptime():
            try:
                return int(float(Path("/proc/uptime").read_text().split()[0]))
            except Exception:
                return None
        def ollama():
            try:
                urllib.request.urlopen(config.OLLAMA_TAGS_URL, timeout=1)
                return "available"
            except Exception:
                return "unavailable"
        r = current_reading() or {}
        sensors = {
            "ldr": "working" if any(v is not None for v in r.get("ldr", {}).values()) else "no_data",
            "soil": "working" if r.get("soil_raw") is not None else "no_data",
            "bme280_temperature": "working" if r.get("temperature") is not None else "no_data",
            "bme280_humidity": "working" if r.get("humidity") is not None else "no_data",
            "bme280_pressure": "working" if r.get("pressure") is not None else "no_data",
            "water_level": "working" if r.get("water_ok") is not None else "no_data",
            "battery": "working" if r.get("battery_v") is not None else "no_data",
            "distance": "working" if r.get("dist") else "no_data",
        }
        times = list(S.resp_times)
        du = shutil.disk_usage("/")
        return jsonify({
            "raspberry": {"cpu_temp_c": cpu_temp(), "load1": round(os.getloadavg()[0], 2), "ram_used_percent": mem(),
                          "disk_used_percent": round(du.used / du.total * 100, 1), "uptime_sec": uptime()},
            "serial": source.info(), "connected": source.connected(),
            "last_sensor_age_sec": None if r.get("ts") is None else round(time.time() - r["ts"], 1),
            "sensors": sensors, "ollama": ollama(),
            "api_response_ms_avg": round(sum(times) / len(times), 1) if times else None,
        })

    # ---------- الأوامر ----------
    def cmd_response(res):
        return jsonify({"ok": res["ok"], "detail": res["detail"], "mode": source.mode}), (200 if res["ok"] else 409)

    @app.post("/api/water")
    @limited
    @auth.require("owner")
    def api_water():
        r = current_reading() or {}
        s = plant_status.soil_percent(r.get("soil_raw"))
        return cmd_response(run_command("WATER", "user", [
            step("observation", "soil_moisture", value=s),
            step("decision", "water_manual"),
            step("action", "pump_max_3s"),
        ]))

    @app.post("/api/light-seek")
    @limited
    @auth.require("owner")
    def api_light():
        return cmd_response(run_command("LIGHT_SEEK", "user", [step("decision", "seek_indirect_light")]))

    @app.post("/api/stop")
    @limited
    @auth.require("owner")
    def api_stop():
        return cmd_response(run_command("STOP", "user"))

    @app.post("/api/resume")
    @limited
    @auth.require("owner")
    def api_resume():
        res = source.send_command("RESUME")
        if res["ok"] or source.mode == "mock":
            S.estop = False
            db.add_event("resume", "user", [], res["detail"], True, actor=g.user["username"])
            return jsonify({"ok": True})
        return cmd_response(res)

    @app.route("/api/settings", methods=["GET", "POST"])
    @limited
    def api_settings():
        user = auth.current_user()
        if user is None:
            return jsonify({"ok": False, "detail": "unauthorized"}), 401
        g.user = user
        if request.method == "GET":
            return jsonify(db.get_settings())
        if user["role"] != "owner":
            return jsonify({"ok": False, "detail": "forbidden"}), 403
        body = request.get_json(silent=True) or {}
        cur = db.get_settings()
        for k, v in body.items():
            rule = SETTINGS_SCHEMA.get(k)
            if rule is None:
                continue
            if rule is bool:
                if isinstance(v, bool): cur[k] = v
            elif isinstance(v, (int, float)) and rule[0] <= v <= rule[1]:
                cur[k] = int(v)
        if body.get("vacation") is True and not body.get("force"):  # فحص الجاهزية
            r = current_reading() or {}
            bat = plant_status.battery_info(r.get("battery_v"))
            issues = []
            if r.get("water_ok") is not True: issues.append("tank_not_ok")
            if bat and bat["percent"] < 30: issues.append("battery_low")
            if not source.connected(): issues.append("offline")
            if issues:
                return jsonify({"ok": False, "detail": "not_ready", "issues": issues}), 409
        db.set_settings(cur)
        db.add_event("settings_changed", "user", [], json.dumps(body, ensure_ascii=False), True, actor=g.user["username"])
        return jsonify({"ok": True, "settings": cur})

    # ---------- الشات ----------
    WATER_RE = re.compile(r"(اسق(ي|ني)?\s*نفس|روّ?ي\s*نفس|water yourself|water me)", re.I)
    LIGHT_RE = re.compile(r"(ابحث(ي)?\s*عن\s*(ال)?ض[وؤ]ء|ضوء\s*أفضل|find (better )?light)", re.I)

    @app.post("/api/chat")
    @limited
    @auth.require("viewer")
    def api_chat():
        body = request.get_json(silent=True) or {}
        q = (body.get("message") or "").strip()
        lang = "ar" if body.get("language") == "ar" else "en"
        if not q:
            return jsonify({"reply": "؟" if lang == "ar" else "Please ask me something!"}), 400

        actions = []
        owners = ", ".join(u["display_name"] for u in db.list_users() if u["role"] == "owner") or "-"
        if (WATER_RE.search(q) or LIGHT_RE.search(q)) and g.user["role"] != "owner":
            return jsonify({"reply": (f"بس مالكيني ({owners}) بقدروا يتحكموا فيّ. بقدر أخبرك عن حالتي." if lang == "ar"
                                      else f"Only my owners ({owners}) can control me. I can tell you how I'm doing, though."),
                            "actions": []})
        if WATER_RE.search(q):
            res = run_command("WATER", "chat", [step("decision", "water_chat")])
            actions.append({"cmd": "WATER", **res})
            return jsonify({"reply": (("رويت نفسي! " if lang == "ar" else "Done, I watered myself! ") if res["ok"]
                                       else ("ما قدرت أروي نفسي. " if lang == "ar" else "I couldn't water myself. ")) + (
                                       "" if res["ok"] else result_text(res, lang)), "actions": actions})
        if LIGHT_RE.search(q):
            res = run_command("LIGHT_SEEK", "chat", [step("decision", "seek_indirect_light")])
            actions.append({"cmd": "LIGHT_SEEK", **res})
            return jsonify({"reply": (("بلّشت أدوّر على ضوء مناسب." if lang == "ar" else "I started looking for suitable light.") if res["ok"]
                                       else ("ما قدرت أتحرك. " if lang == "ar" else "I couldn't move. ") + result_text(res, lang)),
                            "actions": actions})

        s = full_status()
        m = s["metrics"]
        val = lambda k: (m[k]["value"] if m.get(k) else "unavailable")
        bat = s["battery"]["percent"] if s["battery"] else "unavailable"
        events = "; ".join(f'{e["text_key"]}({e["result"]})' for e in db.events(5)) or "none"
        system = (
            f"You are Umm Mahmoud, a friendly Golden Pothos plant inside the Leafy robot. Your owners are: {owners}. "
            f"You are talking with {g.user['display_name']} (role: {g.user['role']}); address them by name sometimes. Reply in {'Arabic' if lang == 'ar' else 'English'}, short and warm. "
            "Use ONLY the readings below. Never invent readings. Never claim you performed an action; actions are done by the system and reported separately. "
            f"Readings: connected={s['connected']}, mode={s['mode']}, soil_moisture={val('soil')}%, light={val('light')}%, "
            f"temperature={val('temperature')}C, air_humidity={val('humidity')}%, water_tank_ok={s['water_ok']}, battery={bat}, "
            f"plant_state={s['plant']['state']}, wellness={s['wellness']['score']}. Recent events: {events}."
        )
        with S.chat_lock:
            msgs = [{"role": "system", "content": system}] + S.chat_history[-config.MAX_CHAT_HISTORY:] + [{"role": "user", "content": q}]
        payload = json.dumps({"model": config.OLLAMA_MODEL, "messages": msgs, "stream": False}).encode()
        req = urllib.request.Request(config.OLLAMA_URL, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                reply = json.loads(resp.read().decode()).get("message", {}).get("content", "").strip()
            with S.chat_lock:
                S.chat_history += [{"role": "user", "content": q}, {"role": "assistant", "content": reply}]
                S.chat_history = S.chat_history[-config.MAX_CHAT_HISTORY:]
            return jsonify({"reply": reply, "actions": [], "source": "leafy_ollama"})
        except urllib.error.URLError:
            fb = (f"المساعد الذكي مش شغال هلأ. رطوبة التربة {val('soil')}% والحرارة {val('temperature')}°C." if lang == "ar"
                  else f"The AI server is not running. Soil moisture is {val('soil')}% and temperature {val('temperature')}°C.")
            return jsonify({"reply": fb, "actions": [], "source": "fallback"})
        except Exception as exc:
            return jsonify({"reply": f"AI error: {exc}", "actions": []}), 500

    # ---------- الكاميرا ----------
    @app.get("/api/camera/stream")
    @auth.require("viewer")
    def api_camera_stream():
        if cv2 is None:
            return jsonify({"ok": False, "detail": "opencv_missing"}), 503
        return Response(
            camera.stream_frames(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
        )

    @app.get("/api/camera/snapshot")
    @auth.require("viewer")
    def api_camera_snapshot():
        frame = camera.grab_frame()
        if frame is None:
            return jsonify({"ok": False, "detail": "camera_unavailable"}), 503
        ok, buf = cv2.imencode(".jpg", frame)
        if not ok:
            return jsonify({"ok": False, "detail": "encode_failed"}), 500
        return Response(buf.tobytes(), mimetype="image/jpeg")

    @app.post("/api/camera/analyze")
    @limited
    @auth.require("viewer")
    def api_camera_analyze():
        body = request.get_json(silent=True) or {}
        lang = "ar" if body.get("language") == "ar" else "en"
        frame = camera.grab_frame()
        if frame is None:
            return jsonify({"ok": False, "detail": "camera_unavailable"}), 503
        ts_str = time.strftime("%Y-%m-%d_%H-%M-%S") + f"_{int((time.time() % 1) * 1000000):06d}"
        img_path = PLANT_IMAGES_DIR / f"plant_{ts_str}.jpg"
        cv2.imwrite(str(img_path), frame)
        if analyzer is None:
            return jsonify({"ok": False, "detail": "analyzer_unavailable"}), 500
        res = analyzer.analyze_image(str(img_path))
        return jsonify({
            "ok": True,
            "description": _camera_description(res, lang),
            "analysis": res,
            "ts": time.time(),
        })

    # ---------- الحسابات ----------
    @app.post("/api/login")
    def api_login():
        b = request.get_json(silent=True) or {}
        res = auth.login(request.remote_addr, b.get("username", ""), b.get("password", ""))
        if res == "rate_limited":
            return jsonify({"ok": False, "detail": "rate_limited"}), 429
        if res is None:
            return jsonify({"ok": False, "detail": "invalid_credentials"}), 401
        token, user = res
        return jsonify({"ok": True, "token": token, "user": user})

    @app.get("/api/me")
    @auth.require("viewer")
    def api_me():
        return jsonify({"ok": True, "user": g.user})

    @app.post("/api/logout")
    @auth.require("viewer")
    def api_logout():
        auth.logout()
        return jsonify({"ok": True})

    @app.post("/api/password")
    @auth.require("viewer")
    def api_password():
        b = request.get_json(silent=True) or {}
        if g.user["username"] == "admin":
            return jsonify({"ok": False, "detail": "forbidden"}), 403
        err = auth.change_password(g.user["username"], b.get("old", ""), b.get("new", ""))
        return (jsonify({"ok": False, "detail": err}), 400) if err else jsonify({"ok": True})

    @app.get("/api/users")
    @auth.require("owner")
    def api_users():
        return jsonify({"users": [auth.public(u) for u in db.list_users()]})

    @app.post("/api/users")
    @limited
    @auth.require("owner")
    def api_users_add():
        b = request.get_json(silent=True) or {}
        err = auth.create_user(b.get("username", ""), b.get("display_name", ""), b.get("password", ""), "viewer")  # المالكين من الطرفية فقط
        if err:
            return jsonify({"ok": False, "detail": err}), (409 if err == "user_exists" else 400)
        db.add_event("user_added", "user", [], (b.get("username") or "").lower(), True, actor=g.user["username"])
        return jsonify({"ok": True})

    @app.delete("/api/users/<username>")
    @limited
    @auth.require("owner")
    def api_users_delete(username):
        u = db.get_user(username.lower())
        if not u:
            return jsonify({"ok": False, "detail": "not_found"}), 404
        if u["role"] == "owner":
            return jsonify({"ok": False, "detail": "cannot_delete_owner"}), 403
        db.delete_user(u["username"])
        db.add_event("user_removed", "user", [], u["username"], True, actor=g.user["username"])
        return jsonify({"ok": True})

    # ---------- mock + frontend ----------
    @app.route("/api/mock/scene", methods=["GET", "POST"])
    @auth.require("owner")
    def api_mock_scene():
        if not isinstance(source, MockSource):
            return jsonify({"error": "only in mock mode"}), 400
        if request.method == "POST":
            try:
                source.set_scene((request.get_json(silent=True) or {}).get("scene", ""))
            except ValueError as exc:
                return jsonify({"error": str(exc)}), 400
        return jsonify(source.info())

    @app.get("/")
    def index():
        if (FRONTEND / "index.html").exists():
            return send_from_directory(FRONTEND, "index.html")
        return jsonify({"ok": True, "app": "leafy"})

    @app.get("/<path:name>")
    def frontend_file(name):
        if name.startswith("api/") or not (FRONTEND / name).exists():
            return jsonify({"error": "not found"}), 404
        return send_from_directory(FRONTEND, name)

    return app


def main():
    app = create_app()
    if not any(u["role"] == "owner" for u in db.list_users()):
        print("WARNING: ما في مالكين! أنشئيهم: python -m backend.users add roaa --name 'رؤى' --role owner")
    print(f"\nLeafy backend: mode='{config.MODE}'  http://<raspberry-ip>:{config.PORT}\n")
    app.run(host=config.HOST, port=config.PORT, threaded=True)


if __name__ == "__main__":
    main()