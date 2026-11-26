import os
import sys
import time

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)
sys.path.insert(0, ROOT)

from src.sensors.arduino_serial import ArduinoSerialReader


def main():
    # فتح الاتصال عبر المنفذ المحقق /dev/ttyUSB0
    reader = ArduinoSerialReader(port="/dev/ttyUSB0")

    print("Connecting to Arduino Mega on /dev/ttyUSB0...")
    print("Reading sensor data... (Press Ctrl+C to stop)")

    try:
        while True:
            data = reader.read_data()

            if data:
                print("\n--- RECEIVED SENSOR DATA ---")
                for key, value in data.items():
                    print(f"{key}: {value}")

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nTest stopped by user.")

    finally:
        reader.close()


if __name__ == "__main__":
    main()