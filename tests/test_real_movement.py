import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from src.movement.movement_controller import MovementController
from src.sensors.arduino_serial import ArduinoSerialReader

# خريطة الأوامر من منطق الحركة إلى أحرف الأردوينو Mega
COMMAND_MAP = {
    "FORWARD": "F",
    "BACKWARD": "B",
    "LEFT": "L",
    "RIGHT": "R",
    "STOP": "S",
}

# خريطة مدخلات المستخدم إلى أوامر الحركة
INPUT_MAP = {
    "F": "FORWARD",
    "B": "BACKWARD",
    "L": "LEFT",
    "R": "RIGHT",
    "S": "STOP",
}

# قيم افتراضية آمنة للحساسات غير المتوفرة (للتجربة فقط)
SAFE_DEFAULTS = {
    "ultrasonic_front_cm": 999.0,
    "edge_front_left_cm": 2.0,
    "edge_front_right_cm": 2.0,
    "edge_back_left_cm": 2.0,
    "edge_back_right_cm": 2.0,
}


def read_sensors(reader):
    """يقرأ بيانات حديثة (يتجاهل القديم المتراكم) ويكمل الناقص بقيم افتراضية آمنة."""
    sensor_data = reader.read_fresh()
    if not sensor_data:
        sensor_data = {}

    missing = [k for k in SAFE_DEFAULTS if k not in sensor_data]
    for key in missing:
        sensor_data[key] = SAFE_DEFAULTS[key]

    return sensor_data, missing


def run_interactive_movement():
    # 1. الاتصال بالأردوينو: بدون تحديد منفذ ليكتشفه الكود تلقائياً
    #    (إذا بدك منفذ معين: ArduinoSerialReader(port="/dev/ttyACM0"))
    reader = ArduinoSerialReader()
    controller = MovementController(obstacle_threshold_cm=15.0, edge_threshold_cm=10.0)

    print("=" * 65)
    print("REAL HARDWARE MOVEMENT TEST (ARDUINO MEGA)")
    print("Commands: F (Forward), B (Backward), L (Left), R (Right), S (Stop), Q (Quit)")
    print("=" * 65)

    # طباعة القراءات الخام مرة وحدة للتأكد من أسماء الحساسات
    time.sleep(1)
    raw_data = reader.read_fresh()
    print("\nRaw sensor data from Arduino (check key names):")
    if raw_data:
        for key, value in raw_data.items():
            print(f"  {key}: {value}")
    else:
        print("  (no data received - using safe defaults)")

    try:
        while True:
            # 2. إدخال الأمر يدوياً
            user_input = input("\nEnter Command (F/B/L/R/S/Q): ").strip().upper()

            if user_input == "Q":
                reader.send_command("S")
                print("Exiting and stopping motors...")
                break

            if user_input not in INPUT_MAP:
                print(" -> Unknown input, ignoring.")
                continue

            target_command = INPUT_MAP[user_input]

            # 3. قراءة حديثة للحساسات بعد الإدخال
            sensor_data, missing = read_sensors(reader)
            if missing:
                print(f" -> Using default values for missing sensors: {missing}")

            # 4. تقييم الأمان عبر MovementController
            final_state, reason = controller.issue_command(target_command, sensor_data)

            # 5. إرسال الحرف المناسب للأردوينو
            arduino_char = COMMAND_MAP.get(final_state, "S")
            reader.send_command(arduino_char)

            print(f" -> Evaluated State : {final_state}")
            print(f" -> Sent to Arduino : {arduino_char}")
            print(f" -> Controller Log  : {reason}")

    except KeyboardInterrupt:
        print("\nEmergency Interrupted!")
        reader.send_command("S")
    finally:
        reader.close()


if __name__ == "__main__":
    run_interactive_movement()