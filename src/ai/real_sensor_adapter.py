import glob
import json
import serial
import time

from datetime import datetime, timezone


class RealSensorAdapter:

    FIELD_MAP = {
        "soil": "soil_raw",

        "ldr_front_left": "ldr_front_left",
        "ldr_front_right": "ldr_front_right",
        "ldr_back_left": "ldr_back_left",
        "ldr_back_right": "ldr_back_right",

        "temp": "temperature",
        "hum": "humidity",
        "pressure": "pressure"
    }

    def __init__(self, port=None, baudrate=115200):

        if port is None:

            ports = (
                glob.glob("/dev/ttyUSB*")
                + glob.glob("/dev/ttyACM*")
            )

            if len(ports) != 1:
                raise RuntimeError(
                    f"Check Arduino ports: {ports}"
                )

            port = ports[0]

        print(f"[SENSORS] Connecting to {port}")

        self.serial = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=0.2
        )

        time.sleep(3)

        self.serial.reset_input_buffer()

        print("[SENSORS] Arduino connected")

    def read_fresh(self, timeout=3.0):

        if not self.serial.is_open:
            return None

        self.serial.reset_input_buffer()

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            line = self.serial.readline().decode(
                "utf-8",
                errors="replace"
            ).strip()

            if not line.startswith("{"):
                continue

            try:
                data = json.loads(line)

            except json.JSONDecodeError:
                continue

            if not isinstance(data, dict):
                continue

            if not any(
                key in data
                for key in self.FIELD_MAP
            ):
                continue

            received_at = datetime.now(
                timezone.utc
            ).isoformat()

            result = {
                new_name: data.get(old_name)
                for old_name, new_name
                in self.FIELD_MAP.items()
            }

            result["received_at"] = received_at

            result["data_source"] = "REAL"

            # Arduino does not send an explicit
            # BME280 connection status.
            result["bme_connected"] = (
                True
                if any(
                    data.get(key) is not None
                    for key in (
                        "temp", "hum", "pressure"
                    )
                )
                else None
            )

            return result

        return None

    def close(self):

        if self.serial.is_open:
            self.serial.close()

            print("[SENSORS] Connection closed")
