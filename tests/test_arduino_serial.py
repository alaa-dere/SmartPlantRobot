import os
import sys
import time

ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)
sys.path.insert(0, ROOT)

# استدعاء الكلاس من ملف arduino_serial
from src.sensors.arduino_serial import ArduinoSerialReader


def main():
    # إنشاء الكائن واستخدام المنفذ الافتراضي للـ Arduino Mega (/dev/ttyACM0)
    reader = ArduinoSerialReader()

    print("Reading real Arduino Mega sensor data...")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            data = reader.read_data()

            if data:
                print("\nReceived sensor data from Arduino Mega:")
                for key, value in data.items():
                    print(f"  {key}: {value}")

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nStopped.")

    finally:
        reader.close()


if __name__ == "__main__":
    main()