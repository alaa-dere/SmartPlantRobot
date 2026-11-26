import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from src.movement.movement_controller import MovementController
from src.sensors.arduino_serial import ArduinoSerialReader

# ============================================================
# الإعدادات
# ============================================================

# أسماء مفاتيح حساسات الضو
KEY_F = "ldr_front"
KEY_B = "ldr_back"
KEY_L = "ldr_left"
KEY_R = "ldr_right"
LDR_KEYS = (KEY_F, KEY_B, KEY_L, KEY_R)

# الضو لازم يزيد عن القراءة العادية للغرفة (baseline) بهالمقدار ليُعتبر ضو حقيقي
MIN_DELTA = 60

# زيادة الضو الأمامي المطلوبة للوقوف (وصلنا للضو)
TARGET_DELTA = 250

# إذا الحساس الأمامي أقل من الأقوى بهالفرق أو أقل، نعتبر الضو قدامنا ونمشي للأمام
DIFF_THRESHOLD = 50

# حساسية كل حساس (الحساس الخلفي عادة أضعف، فنضخم قراءته)
GAIN = {
    KEY_F: 1.0,
    KEY_B: 1.5,
    KEY_L: 1.0,
    KEY_R: 1.0,
}

CALIBRATION_SAMPLES = 12     # عدد القراءات لحساب القراءة العادية
CALIBRATION_DELAY = 0.4      # ثانية بين القراءات (نفس معدل إرسال الأردوينو)
LOOP_DELAY = 0.3

COMMAND_MAP = {
    "FORWARD": "F",
    "BACKWARD": "B",
    "LEFT": "L",
    "RIGHT": "R",
    "STOP": "S",
}


def calibrate(reader):
    """يحسب متوسط قراءة كل حساس بالإضاءة العادية (بدون فلاش)."""
    sums = {k: 0.0 for k in LDR_KEYS}
    count = 0
    for _ in range(CALIBRATION_SAMPLES):
        data = reader.read_data()
        if data and all(k in data for k in LDR_KEYS):
            for k in LDR_KEYS:
                sums[k] += float(data[k])
            count += 1
        time.sleep(CALIBRATION_DELAY)

    if count == 0:
        raise RuntimeError("No LDR data received during calibration.")
    return {k: sums[k] / count for k in LDR_KEYS}


def decide(dF, dB, dL, dR):
    """يقرر الحركة بناء على زيادة الضو فوق القراءة العادية لكل حساس."""
    best = max(dF, dB, dL, dR)

    # ما في ضو حقيقي
    if best < MIN_DELTA:
        return "STOP", "NO REAL LIGHT -> Standing By (STOP)"

    # وصلنا لمكان مضيء قدامنا
    if dF >= TARGET_DELTA:
        return "STOP", f"SUNLIGHT REACHED! Front light OK (dF:{dF:.0f})"

    # الحساس الأمامي من الأقوى -> الضو قدامنا
    if dF >= best - DIFF_THRESHOLD and dF >= MIN_DELTA:
        return "FORWARD", f"APPROACHING LIGHT FORWARD (dF:{dF:.0f})"

    if best == dL:
        return "LEFT", f"TURNING LEFT TOWARDS LIGHT (dL:{dL:.0f})"
    if best == dR:
        return "RIGHT", f"TURNING RIGHT TOWARDS LIGHT (dR:{dR:.0f})"
    return "BACKWARD", f"LIGHT IS BEHIND! Moving Backward (dB:{dB:.0f})"


def run_light_chaser():
    reader = ArduinoSerialReader()
    controller = MovementController(
        obstacle_threshold_cm=15.0, edge_threshold_cm=10.0
    )

    print("=" * 65)
    print("AUTONOMOUS LIGHT CHASER ROBOT (CALIBRATED)")
    print("Press Ctrl+C to stop.")
    print("=" * 65)

    try:
        reader.send_command("S")
        print("\nCalibrating... keep the flashlight OFF and don't cover sensors.")
        baseline = calibrate(reader)
        print("Baseline (normal room light):")
        for k in LDR_KEYS:
            print(f"  {k}: {baseline[k]:.0f}")
        print("\nReady! Shine the flashlight at the robot.\n")

        while True:
            sensor_data = reader.read_data()
            if not sensor_data or not all(k in sensor_data for k in LDR_KEYS):
                time.sleep(0.1)
                continue

            sensor_data.setdefault("ultrasonic_front_cm", 999.0)
            sensor_data.setdefault("edge_front_left_cm", 2.0)
            sensor_data.setdefault("edge_front_right_cm", 2.0)
            sensor_data.setdefault("edge_back_left_cm", 2.0)
            sensor_data.setdefault("edge_back_right_cm", 2.0)

            # الزيادة فوق القراءة العادية (مع تضخيم الحساسات الضعيفة)
            deltas = {}
            for k in LDR_KEYS:
                raw = float(sensor_data[k])
                deltas[k] = max(0.0, raw - baseline[k]) * GAIN[k]

            dF, dB, dL, dR = (
                deltas[KEY_F], deltas[KEY_B], deltas[KEY_L], deltas[KEY_R]
            )

            target_command, decision_msg = decide(dF, dB, dL, dR)

            final_state, reason = controller.issue_command(
                target_command, sensor_data
            )
            arduino_char = COMMAND_MAP.get(final_state, "S")
            reader.send_command(arduino_char)

            print(
                f"\n[RAW]    F:{sensor_data[KEY_F]:.0f} | B:{sensor_data[KEY_B]:.0f} "
                f"| L:{sensor_data[KEY_L]:.0f} | R:{sensor_data[KEY_R]:.0f}"
            )
            print(
                f"[DELTA]  F:{dF:.0f} | B:{dB:.0f} | L:{dL:.0f} | R:{dR:.0f}"
            )
            print(f" -> Decision: {decision_msg}")
            print(f" -> Action  : {final_state} ('{arduino_char}')")
            if final_state != target_command:
                print(f" -> Controller: {reason}")

            time.sleep(LOOP_DELAY)

    except KeyboardInterrupt:
        print("\n[STOP] Stopping robot...")
        reader.send_command("S")
    finally:
        reader.close()


if __name__ == "__main__":
    run_light_chaser()