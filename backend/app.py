
import json
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if "backend" in sys.modules and hasattr(sys.modules["backend"], "__path__"):
    if str(BACKEND_DIR) not in sys.modules["backend"].__path__:
        sys.modules["backend"].__path__.insert(0, str(BACKEND_DIR))

from . import config, plant_status
from .sensor_source import MockSource, make_source

FRONTEND = BACKEND_DIR.parent / "frontend"
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "leafy"
MAX_CHAT_HISTORY = 6


def create_app(source=None, start_background=True):
    app = Flask(__name__, static_folder=None)

    source = source or make_source()
    history = deque(maxlen=config.HISTORY_MAX_POINTS)
    chat_history = []

    app.config["SOURCE"] = source
    app.config["HISTORY"] = history

    def current_status():
        reading = source.latest()
        status = plant_status.build_status(
            reading, source.mode, source.connected()
        )
        ldr_raw = (reading or {}).get("ldr", {})
        status["ldr_percent"] = [
            plant_status.light_percent({k: ldr_raw.get(k)}) or 0.0
            for k in plant_status.LDR_KEYS
        ]
        status["pressure"] = (reading or {}).get("pressure")
        return status

    def record_history_point():
        status = current_status()
        if not status["connected"]:
            return
        m = status["metrics"]

        def val(name):
            return m[name]["value"] if m[name] else None

        history.append({
            "t": round(time.time(), 1),
            "soil": val("soil"),
            "light": val("light"),
            "temperature": val("temperature"),
            "humidity": val("humidity"),
        })

    def history_loop():
        while True:
            try:
                record_history_point()
            except Exception:
                pass
            time.sleep(config.HISTORY_EVERY_SEC)

    app.config["RECORD_HISTORY_POINT"] = record_history_point

    if start_background:
        source.start()
        threading.Thread(target=history_loop, daemon=True).start()

    @app.after_request
    def headers(response):
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        return response

    @app.get("/api/status")
    def api_status():
        return jsonify(current_status())

    @app.get("/api/history")
    def api_history():
        minutes = request.args.get("minutes", default=30, type=float)
        since = time.time() - minutes * 60
        points = [p for p in list(history) if p["t"] >= since]
        return jsonify({"points": points})

    @app.get("/api/raw")
    def api_raw():
        return jsonify({
            "reading": source.latest(),
            "source": source.info(),
            "connected": source.connected(),
        })

    @app.get("/api/health")
    def api_health():
        return jsonify({"ok": True, "mode": source.mode})

    @app.route("/api/water", methods=["POST", "OPTIONS"])
    def api_water():
        if request.method == "OPTIONS":
            return ("", 204)
        ser = getattr(source, "_serial", None)
        sent = False
        if ser is not None and getattr(ser, "is_open", False):
            try:
                ser.write(b"WATER\n")
                sent = True
            except Exception as exc:
                return jsonify({"ok": False, "error": str(exc)}), 500
        return jsonify({"ok": True, "mode": source.mode, "hardware_sent": sent})

    @app.route("/api/light-seek", methods=["POST", "OPTIONS"])
    def api_light_seek():
        if request.method == "OPTIONS":
            return ("", 204)
        ser = getattr(source, "_serial", None)
        sent = False
        if ser is not None and getattr(ser, "is_open", False):
            try:
                ser.write(b"LIGHT_SEEK\n")
                sent = True
            except Exception as exc:
                return jsonify({"ok": False, "error": str(exc)}), 500
        return jsonify({"ok": True, "mode": source.mode, "hardware_sent": sent})

    @app.route("/api/chat", methods=["POST", "OPTIONS"])
    def api_chat():
        if request.method == "OPTIONS":
            return ("", 204)
        nonlocal chat_history
        body = request.get_json(silent=True) or {}
        question = body.get("message", "").strip()
        if not question:
            return jsonify({"reply": "Please ask me something!"}), 400

        status = current_status()
        m = status["metrics"]
        soil_v = m["soil"]["value"] if m.get("soil") else "unknown"
        light_v = m["light"]["value"] if m.get("light") else "unknown"
        temp_v = m["temperature"]["value"] if m.get("temperature") else "unknown"
        hum_v = m["humidity"]["value"] if m.get("humidity") else "unknown"

        sensor_context = (
            f"Current sensor context (connected={status['connected']}, mode={status['mode']}): "
            f"soil_moisture={soil_v}%, light_level={light_v}%, "
            f"temperature={temp_v}C, air_humidity={hum_v}%, "
            f"plant_state={status['plant']['state']}."
        )

        messages = [{"role": "system", "content": sensor_context}]
        messages.extend(chat_history[-MAX_CHAT_HISTORY:])
        messages.append({"role": "user", "content": question})

        payload = json.dumps({
            "model": OLLAMA_MODEL,
            "messages": messages,
            "stream": False,
        }).encode("utf-8")

        req = urllib.request.Request(
            OLLAMA_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                reply = result.get("message", {}).get("content", "").strip()
            chat_history.append({"role": "user", "content": question})
            chat_history.append({"role": "assistant", "content": reply})
            chat_history = chat_history[-MAX_CHAT_HISTORY:]
            return jsonify({"reply": reply, "source": "leafy_ollama"})
        except urllib.error.URLError:
            return jsonify({
                "reply": f"Ollama server is not running yet. My current soil moisture is {soil_v}% and temperature is {temp_v}°C.",
                "source": "fallback",
            })
        except Exception as exc:
            return jsonify({"reply": f"AI error: {exc}"}), 500

    @app.get("/api/mock/scene")
    def api_mock_scene_get():
        if not isinstance(source, MockSource):
            return jsonify({"error": "only in mock mode"}), 400
        return jsonify(source.info())

    @app.post("/api/mock/scene")
    def api_mock_scene_set():
        if not isinstance(source, MockSource):
            return jsonify({"error": "only in mock mode"}), 400
        scene = (request.get_json(silent=True) or {}).get("scene", "")
        try:
            source.set_scene(scene)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(source.info())

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND, "index.html")

    @app.get("/<path:name>")
    def frontend_file(name):
        if name.startswith("api/"):
            return jsonify({"error": "not found"}), 404
        return send_from_directory(FRONTEND, name)

    return app


def main():
    app = create_app()
    print(f"\nLeafy is running in '{config.MODE}' mode")
    print(f"Open on this device:   http://localhost:{config.PORT}")
    print(f"Open from your phone:  http://<raspberry-ip>:{config.PORT}\n")
    app.run(host=config.HOST, port=config.PORT, threaded=True)


if __name__ == "__main__":
    main()