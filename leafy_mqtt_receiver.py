
import json
import os
import tempfile
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path

import paho.mqtt.client as mqtt

# MQTT Settings
MQTT_HOST = "127.0.0.1"
MQTT_PORT = 1883
MQTT_USER = "leafy"
MQTT_TOPIC = "leafy/sensors"

# Save latest readings here
OUTPUT_FILE = Path.home() / "SmartPlantRobot" / "latest_sensors.json"


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("MQTT connected successfully!")
        client.subscribe(MQTT_TOPIC, qos=0)
        print("Waiting for ESP32 readings...")
    else:
        print("MQTT connection failed:", reason_code)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode("utf-8"))

        if not isinstance(data, dict):
            print("Invalid sensor data")
            return

        # Add reception timestamp for stale-data detection
        data["received_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

        # Write file atomically
        fd, temp_name = tempfile.mkstemp(
            dir=OUTPUT_FILE.parent,
            prefix=".leafy_",
            suffix=".tmp"
        )

        try:
            with os.fdopen(fd, "w") as f:
                json.dump(data, f, indent=2)
            os.replace(temp_name, OUTPUT_FILE)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

        print("\n========== LEAFY SENSORS ==========")
        print("Soil:", data.get("soil_raw"))
        print("Temperature:", data.get("temperature"))
        print("Humidity:", data.get("humidity"))
        print("Pressure:", data.get("pressure"))
        print("LDR Front:", data.get("ldr_front"))
        print("LDR Back:", data.get("ldr_back"))
        print("LDR Left:", data.get("ldr_left"))
        print("LDR Right:", data.get("ldr_right"))
        print("BME280:", data.get("bme_connected"))
        print("Received:", data["received_at"])
        print("===================================")

    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        print("Invalid MQTT payload:", e)


def main():
    password = getpass("Enter MQTT password: ")

    client = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="leafy-pi-sensors"
    )

    client.username_pw_set(MQTT_USER, password)
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)

    try:
        client.loop_forever()
    except KeyboardInterrupt:
        print("\nStopping MQTT receiver...")
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
