import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from src.movement.movement_controller import MovementController
from src.sensors.arduino_serial import ArduinoSerialReader

# ============================================================
# الإعدادات: عدليها حسب حساسات الضو عندك
# ============================================================

# أسماء مفاتيح حساسات الضو كما بتجي من الأردوينو (اسم:قيمة)
# "front" اختياري: حطيه None إذا ما عندك حساس أمامي
LIGHT_KEYS = {
    "left": "light_left",
    "right": "light_right",
    "front": None,
}

# إذا القيمة بتصغر لما الضو يزيد (توصيل LDR معكوس) خليها True
INVERT_READINGS = False
ADC_MAX = 1023.0            # أعلى قيمة للـ analogRead

BRIGHT_STOP_THRESHOLD = 700   # لما أعلى قراءة توصل لهاد الرقم = مكان مضيء كفاية -> وقوف
STOP_CONFIRMATIONS = 3        # عدد القراءات المتتالية لتأكيد الوقوف (تجنب الضجيج)
DIRECTION_DEADBAND = 40       # فرق أقل من هيك بين اليمين واليسار = الضو أمامنا
MIN_USEFUL_LIGHT = 100        # أقل من هيك = ما في ضو واضح، نبدأ بحث دوراني

FORWARD_STEP_SEC = 0.30       # مدة كل خطوة للأمام
TURN_STEP_SEC = 0.15          # مدة كل دورة قصيرة
PAUSE_SEC = 0.15              # توقف قصير لقراءة الحساسات بثبات
MAX_SEARCH_STEPS = 40         # أقصى عدد خطوات دوران للبحث عن ضو قبل الاستسلام

COMMAND_MAP = {
    "FORWARD": "F",
    "BACKWARD": "B",
    "LEFT": "L",
    "RIGHT": "R",
    "STOP": "S",
}

# قيم افتراضية آمنة لحساسات المسافة/الحواف غير المتوفرة (نفس اختبار الحركة السابق)
SAFE_DEFAULTS = {
    "ultrasonic_front_cm": 999.0,
    "edge_front_left_cm": 2.0,
    "edge_front_right_cm": 2.0,
    "edge_back_left_cm": 2.0,
    "edge_back_right_cm": 2.0,
}


def read_all(reader):
    data = reader.read_data() or {}
    data = dict(data)
    for key, default in SAFE_DEFAULTS.items():
        data.setdefault(key, default)
    return data


def get_light(data):
    """يرجع قيم الضو (left, right, front) بحيث الرقم الأكبر = ضو أكثر، أو None إذا ناقصة."""
    values = {}
    for name, key in LIGHT_KEYS.items():
        if key is None:
            values[name] = None
            continue
        if key not in data:
            return None
        v = float(data[key])
        values[name] = (ADC_MAX - v) if INVERT_READINGS else v
    return values


def decide(light):
    """يقرر الاتجاه حسب الضو. يرجع (command, note)."""
    left, right, front = light["left"], light["right"], light["front"]

    readings = [v for v in (left, right, front) if v is not None]
    brightest = max(readings)

    # ما في ضو واضح بأي اتجاه -> بحث بالدوران
    if brightest < MIN_USEFUL_LIGHT:
        return "SEARCH", "no clear light, searching"

    # حساس أمامي أقوى من الجانبين -> الضو قدامنا
    if front is not None and front >= max(left, right):
        return "FORWARD", "light is in front"

    diff = left - right
    if abs(diff) <= DIRECTION_DEADBAND:
        return "FORWARD", "light balanced, going forward"
    if diff > 0:
        return "LEFT", "light stronger on the left"
    return "RIGHT", "light stronger on the right"


def pulse(reader, controller, command, sensor_data, duration):
    """ينفذ أمر لمدة قصيرة بعد فحص الأمان ثم يوقف. يرجع (final_state, reason)."""
    final_state, reason = controller.issue_command(command, sensor_data)
    reader.send_command(COMMAND_MAP.get(final_state, "S"))
    if final_state != "STOP":
        time.sleep(duration)
    reader.send_command("S")
    return final_state, reason


def run_light_follow():
    reader = ArduinoSerialReader()
    controller = MovementController(obstacle_threshold_cm=15.0, edge_threshold_cm=10.0)

    print("=" * 65)
    print("LIGHT FOLLOWING (stops automatically in a bright spot)")
    print("Press Ctrl+C to stop at any time.")
    print("=" * 65)

    time.sleep(1)
    stop_count = 0
    search_steps = 0

    try:
        while True:
            data = read_all(reader)
            light = get_light(data)

            if light is None:
                print("Light sensor keys not found. Keys received from Arduino:")
                print(f"  {sorted(data.keys())}")
                print("Fix LIGHT_KEYS at the top of the file. Stopping.")
                break

            readings = [v for v in light.values() if v is not None]
            brightest = max(readings)
            print(
                f"L={light['left']:.0f}  R={light['right']:.0f}  "
                f"F={light['front'] if light['front'] is not None else '-'}  "
                f"max={brightest:.0f}"
            )

            # 1. وصلنا لمكان مضيء كفاية؟ (نتأكد عدة قراءات)
            if brightest >= BRIGHT_STOP_THRESHOLD:
                stop_count += 1
                if stop_count >= STOP_CONFIRMATIONS:
                    reader.send_command("S")
                    print("\nFound a bright spot. Stopped.")
                    break
                time.sleep(PAUSE_SEC)
                continue
            stop_count = 0

            # 2. قرار الاتجاه
            command, note = decide(light)

            if command == "SEARCH":
                search_steps += 1
                if search_steps > MAX_SEARCH_STEPS:
                    reader.send_command("S")
                    print("\nNo light found after a full search. Stopped.")
                    break
                state, reason = pulse(reader, controller, "RIGHT", data, TURN_STEP_SEC)
                print(f" -> SEARCH ({search_steps}/{MAX_SEARCH_STEPS}) | {state} | {reason}")
            else:
                search_steps = 0
                duration = FORWARD_STEP_SEC if command == "FORWARD" else TURN_STEP_SEC
                state, reason = pulse(reader, controller, command, data, duration)
                print(f" -> {note} | {state} | {reason}")

                # إذا فعّل الـ Controller إيقاف طوارئ (عائق/حافة) نوقف ونطلع
                if state == "STOP" and command != "STOP":
                    print("\nSafety stop triggered. Ending run.")
                    break

            time.sleep(PAUSE_SEC)

    except KeyboardInterrupt:
        print("\nInterrupted by user!")
        reader.send_command("S")
    finally:
        reader.close()


if __name__ == "__main__":
    run_light_follow()