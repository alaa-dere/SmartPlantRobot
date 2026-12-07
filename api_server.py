import json
import os
import time
import urllib.request
import urllib.error
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SENSORS_FILE = os.path.join(BASE_DIR, "latest_sensors.json")

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "leafy"
SERIAL_PORT = "/dev/ttyUSB0"
SERIAL_BAUD = 115200
MAX_HISTORY = 6

chat_history = []

@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response

def read_sensors():
    default_data = {
        "soil": 65.0,
        "temp": 24.0,
        "hum": 58.0,
        "pressure": 1013.0,
        "battery": 85.0,
        "tankOk": True,
        "ldr": [70.0, 55.0, 40.0, 45.0]
    }
    if os.path.exists(SENSORS_FILE):
        try:
            with open(SENSORS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {
                "soil": float(data.get("soil_moisture", data.get("soil", default_data["soil"]))),
                "temp": float(data.get("temperature", data.get("temp", default_data["temp"]))),
                "hum": float(data.get("humidity", data.get("hum", default_data["hum"]))),
                "pressure": float(data.get("pressure", default_data["pressure"])),
                "battery": float(data.get("battery", default_data["battery"])),
                "tankOk": bool(data.get("tank_ok", data.get("tankOk", default_data["tankOk"]))),
                "ldr": data.get("ldr", [
                    float(data.get("ldr_front", 70.0)),
                    float(data.get("ldr_back", 55.0)),
                    float(data.get("ldr_left", 40.0)),
                    float(data.get("ldr_right", 45.0)),
                ]),
            }
        except Exception as e:
            print("Error reading sensors file:", e)
    return default_data

def save_sensors(sensors):
    try:
        with open(SENSORS_FILE, "w", encoding="utf-8") as f:
            json.dump(sensors, f, indent=2)
    except Exception as e:
        print("Error saving sensors file:", e)

def send_arduino_command(cmd):
    if not os.path.exists(SERIAL_PORT):
        return False
    try:
        import serial
        with serial.Serial(SERIAL_PORT, SERIAL_BAUD, timeout=2) as ser:
            time.sleep(0.2)
            ser.write(f"{cmd}\n".encode("utf-8"))
        print(f"[{datetime.now()}] Sent to Arduino ({SERIAL_PORT}): {cmd}")
        return True
    except Exception as e:
        print(f"Serial command failed: {e}")
        return False

def ask_ollama(user_message, sensors):
    global chat_history
    ldr = sensors["ldr"]
    light_avg = round(sum(ldr) / len(ldr)) if ldr else 0
    sensor_context = (
        f"Live plant sensor readings for Umm Mahmoud (Golden Pothos): "
        f"Soil moisture={round(sensors['soil'])}%, Temperature={round(sensors['temp'])}°C, "
        f"Air humidity={round(sensors['hum'])}%, Average light={light_avg}%, "
        f"Water tank={'Available' if sensors['tankOk'] else 'Empty'}, Battery={round(sensors['battery'])}%."
    )

    messages = [{"role": "system", "content": sensor_context}]
    messages.extend(chat_history[-MAX_HISTORY:])
    messages.append({"role": "user", "content": user_message})

    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False
    }).encode("utf-8")

    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        reply = result.get("message", {}).get("content", "").strip()

    chat_history.append({"role": "user", "content": user_message})
    chat_history.append({"role": "assistant", "content": reply})
    chat_history = chat_history[-MAX_HISTORY:]
    return reply

@app.route("/api/sensors", methods=["GET"])
def get_sensors():
    return jsonify({"status": "ok", "sensors": read_sensors()})

@app.route("/api/water", methods=["POST", "OPTIONS"])
def trigger_water():
    if request.method == "OPTIONS":
        return ("", 204)
    sensors = read_sensors()
    if not sensors["tankOk"]:
        return jsonify({"ok": False, "message": "Water tank is empty"}), 400

    hw_sent = send_arduino_command("WATER")
    if not hw_sent:
        # تحديث القراءة في الملف عند التجربة بدون أردوينو
        sensors["soil"] = min(100.0, sensors["soil"] + 20.0)
        save_sensors(sensors)

    print(f"[{datetime.now()}] Watering executed (hardware={hw_sent})")
    return jsonify({"ok": True, "hardware": hw_sent, "sensors": sensors})

@app.route("/api/light-seek", methods=["POST", "OPTIONS"])
def trigger_light_seek():
    if request.method == "OPTIONS":
        return ("", 204)
    hw_sent = send_arduino_command("LIGHT_SEEK")
    print(f"[{datetime.now()}] Light seeking executed (hardware={hw_sent})")
    return jsonify({"ok": True, "hardware": hw_sent})

@app.route("/api/chat", methods=["POST", "OPTIONS"])
def chat_endpoint():
    if request.method == "OPTIONS":
        return ("", 204)
    body = request.get_json(silent=True) or {}
    user_msg = body.get("message", "").strip()
    if not user_msg:
        return jsonify({"reply": "Please ask me something!"}), 400

    sensors = read_sensors()
    try:
        reply = ask_ollama(user_msg, sensors)
        return jsonify({"reply": reply, "source": "ollama"})
    except urllib.error.URLError:
        # في حال لم يكن سيرفر Ollama يعمل حالياً على الراسبيري
        fallback = (
            f"(Ollama offline) My soil moisture is {round(sensors['soil'])}%, "
            f"temperature is {round(sensors['temp'])}°C, and humidity is {round(sensors['hum'])}%."
        )
        return jsonify({"reply": fallback, "source": "fallback"})
    except Exception as e:
        return jsonify({"reply": f"AI error: {e}"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)