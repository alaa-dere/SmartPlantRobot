import json
import math
import statistics
import sys
import time
import serial

# ==========================================
# SMART PLANT - NATURAL LIGHT SEEKER
# Raspberry Pi + Arduino Mega
#
# LDR corners: front-left, front-right,
#              back-left,  back-right
#
# EVERY CHECK_INTERVAL_SEC (10 minutes):
#   SCAN   turn around in small steps, measuring
#          after every step. It STOPS TURNING as soon
#          as it faces a suitable light.
#   ALIGN  (no suitable light seen) face the best
#          direction of the full circle
#   SEEK   move toward it until it is suitable
#   FINISH face it precisely, drive forward a little,
#          STOP
#   WAIT   stay still until the next check
#
# If no suitable light is found it keeps searching
# (turn, measure, rest, repeat) - it never stops
# on "unclear".
#
# Helpers:
#   python3 natural_light_seeker.py --calibrate
#   python3 natural_light_seeker.py --turn-test
# ==========================================

PORT = "/dev/ttyUSB1"
BAUD = 115200

KEYS = {
    "fl": "ldr_front_left",
    "fr": "ldr_front_right",
    "bl": "ldr_back_left",
    "br": "ldr_back_right"
}

DIRECTIONS = tuple(KEYS)

# ==========================================
# LIGHT SETTINGS
# ==========================================

# Raw value of each LDR in EVEN light (score 1.0).
# Positions changed -> re-measure with:
#   python3 natural_light_seeker.py --calibrate
REFERENCE_RAW = {
    "fl": 115.0,
    "fr": 120.0,
    "bl": 130.0,
    "br": 175.0,
}
# Experimental light threshold:
# front raw <= this  ->  light is suitable
GOOD_FRONT_RAW = 45.0

# Smaller ADC = brighter (this script assumes True)
LOWER_IS_BRIGHTER = True

# ==========================================
# MOTOR DIRECTION
# ==========================================

# R physically RIGHT
# L physically LEFT
SWAP_TURNS = False

SWAP_LEFT_RIGHT = False

# ==========================================
# SENSOR SETTINGS
# ==========================================

SAMPLES = 5
MAX_WAIT_FOR_DATA = 1.0

MIN_CONTRAST = 0.12
ALIGN_TOLERANCE_DEG = 30

RETRY_CHANGE = 0.28

# If no valid sensor data for this long -> exit
SENSOR_TIMEOUT_SEC = 10.0

# ==========================================
# CHECK CYCLE
# ==========================================

# A full light check happens every 10 minutes
CHECK_INTERVAL_SEC = 600.0

# While waiting, look at the light every
# MONITOR_SEC. If it changed a lot, check early
# (but not more often than MIN_SEARCH_GAP_SEC).
RECHECK_ON_LIGHT_CHANGE = True
MONITOR_SEC = 10.0
MIN_SEARCH_GAP_SEC = 60.0

# Turn pulses that make ONE FULL CIRCLE.
# Tune with:  --turn-test
SCAN_STEPS = 24

# After the scan, turn until the front light is
# this fraction of the best one seen.
# Best front index must beat the worst one seen during
# the scan by at least this much, or there is "no light".
SCAN_MIN_RISE = 0.06

ALIGN_MATCH = 0.85
ALIGN_EXTRA_STEPS = 6

# No light at all (dark room): rest this long, then
# search again. It NEVER gives up.
NO_LIGHT_PAUSE_SEC = 5.0

# Search failed for another reason: retry after this
RETRY_DELAY_SEC = 3.0

# When suitable light is found: face it precisely,
# drive forward a little, then stop.
FINE_ALIGN_DEG = 12
FINE_ALIGN_STEPS = 6
FINAL_FORWARD_STEPS = 6

# Total forward pulses allowed per light check (including
# retries). Safety: no obstacle sensors, so it can never
# walk on forever. When used up it STOPS and waits.
MAX_TRAVEL_PER_CHECK = 60

TRAVEL = {"steps": 0}

# ==========================================
# MOTOR SETTINGS
# ==========================================

TURN_PULSE = 0.16
MIN_TURN_PULSE = 0.08
FORWARD_PULSE = 0.22
SETTLE = 0.20

# Limits PER CHECK (safety: no obstacle sensors)
MAX_TURNS = 40
MAX_FORWARD = 50
MAX_APPROACH_STEPS = 120

# ==========================================
# SERIAL COMMAND
# ==========================================

def send(ser, command):
    ser.write(command.encode("ascii"))
    ser.flush()


# ==========================================
# READ LDR JSON
# ==========================================

def read_one(ser):

    deadline = time.monotonic() + MAX_WAIT_FOR_DATA

    while time.monotonic() < deadline:

        line = ser.readline().decode(
            "utf-8",
            errors="ignore"
        ).strip()

        if not line.startswith("{"):
            continue

        try:
            data = json.loads(line)

            raw = {
                name: float(data[key])
                for name, key in KEYS.items()
            }

            if not all(
                math.isfinite(value)
                and 0 <= value <= 1023
                for value in raw.values()
            ):
                continue

            if SWAP_LEFT_RIGHT:
                raw["fl"], raw["fr"] = (
                    raw["fr"],
                    raw["fl"]
                )
                raw["bl"], raw["br"] = (
                    raw["br"],
                    raw["bl"]
                )

            return raw

        except (ValueError, KeyError, TypeError):
            continue

    return None


# ==========================================
# STABLE SENSOR READINGS
# ==========================================

def measure(ser, samples=SAMPLES):

    # Throw away old lines that piled up while
    # the robot was moving: only FRESH readings.
    ser.reset_input_buffer()

    values = []

    for _ in range(samples):

        result = read_one(ser)

        if result is None:
            send(ser, "S")
            return None

        values.append(result)

    return {
        d: statistics.median(
            item[d] for item in values
        )
        for d in DIRECTIONS
    }


def wait_for_sensors(ser):
    """Motors stay stopped until readings come back."""

    start = time.monotonic()

    while True:

        send(ser, "S")

        raw = measure(ser)

        if raw is not None:
            return raw

        waited = time.monotonic() - start

        print(
            f"NO SENSOR DATA - motors stopped "
            f"({waited:.0f}s)"
        )

        if waited >= SENSOR_TIMEOUT_SEC:
            raise RuntimeError(
                "LDR data missing - motors stopped"
            )

        time.sleep(1.0)


# ==========================================
# LIGHT SCORES
# ==========================================

def scores(raw):

    return {
        d: REFERENCE_RAW[d] / max(raw[d], 5.0)
        for d in DIRECTIONS
    }


# ==========================================
# FRONT HELPERS (4 CORNERS)
# ==========================================

def front_raw(raw):
    return (raw["fl"] + raw["fr"]) / 2.0


def front_score(sc):
    return (sc["fl"] + sc["fr"]) / 2.0


# ==========================================
# ESTIMATE LIGHT DIRECTION
# ==========================================

def estimate(raw):

    sc = scores(raw)

    x = (sc["fr"] + sc["br"]) - (sc["fl"] + sc["bl"])
    y = (sc["fl"] + sc["fr"]) - (sc["bl"] + sc["br"])

    norm = math.hypot(x, y)

    spread = max(sc.values()) - min(sc.values())

    if spread < MIN_CONTRAST or norm < 0.10:
        return sc, None

    angle = math.degrees(math.atan2(x, y))

    return sc, angle


# ==========================================
# WEAK-CONTRAST DIRECTION
# Facing a light straight on gives LOW contrast
# (both front sensors equal), so estimate() may say
# "unclear" even though the light is dead ahead.
# ==========================================

def weak_front_angle(sc):
    """Direction WITHOUT the contrast thresholds.

    Only used inside SEEK, after the scan already
    proved that a light exists."""

    x = (sc["fr"] + sc["br"]) - (sc["fl"] + sc["bl"])
    y = (sc["fl"] + sc["fr"]) - (sc["bl"] + sc["br"])

    if math.hypot(x, y) < 0.06:
        return None

    return math.degrees(math.atan2(x, y))


# ==========================================
# FRONT ALIGNMENT
# ==========================================

def aligns(sc, angle):

    return (
        angle is not None
        and abs(angle) <= ALIGN_TOLERANCE_DEG
        and max(sc["fl"], sc["fr"]) >= 0.86 * max(sc.values())
    )


# ==========================================
# MOTOR DIRECTION
# ==========================================

def turn_command(direction):

    if direction == "right":
        return "L" if SWAP_TURNS else "R"

    return "R" if SWAP_TURNS else "L"


# ==========================================
# MOTOR PULSE
# ==========================================

def pulse(ser, command, seconds):

    try:
        send(ser, command)
        time.sleep(seconds)

    finally:
        send(ser, "S")

    time.sleep(SETTLE)


# ==========================================
# DISPLAY SENSOR READINGS
# ==========================================

def report(raw, sc, angle, status):

    label = (
        "UNCLEAR"
        if angle is None
        else f"{angle:+.0f}deg"
    )

    print(
        f"[{status}] "
        f"RAW FL:{raw['fl']:.0f} "
        f"FR:{raw['fr']:.0f} "
        f"BL:{raw['bl']:.0f} "
        f"BR:{raw['br']:.0f}"
    )

    print(
        f"INDEX FL:{sc['fl']:.2f} "
        f"FR:{sc['fr']:.2f} "
        f"BL:{sc['bl']:.2f} "
        f"BR:{sc['br']:.2f} "
        f"ANGLE:{label}"
    )


# ==========================================
# DETECT LIGHT CHANGE
# ==========================================

def changed_significantly(current, saved):

    if saved is None:
        return True

    current_scores = scores(current)
    saved_scores = scores(saved)

    difference = max(
        abs(current_scores[d] - saved_scores[d])
        for d in DIRECTIONS
    )

    return difference >= RETRY_CHANGE


# ==========================================
# IS THIS POSITION SUITABLE?
# Facing the light + bright enough in front.
# ==========================================

def suitable_now(raw):

    sc, angle = estimate(raw)

    if angle is None:
        angle = weak_front_angle(sc)

    return (
        angle is not None
        and aligns(sc, angle)
        and front_raw(raw) <= GOOD_FRONT_RAW
    )


def confirm_suitable(ser):
    """Second fresh reading. Returns (True/False/None, raw)."""

    confirm = measure(ser)

    if confirm is None:
        return None, None

    return suitable_now(confirm), confirm


# ==========================================
# STEP 1: SCAN
# Turn in small steps. STOP as soon as a suitable
# light is in front (no need to finish the circle).
# ==========================================

def scan(ser, first):

    raw = first
    records = []

    for k in range(SCAN_STEPS + 1):

        if k > 0:

            pulse(ser, turn_command("right"), TURN_PULSE)

            raw = measure(ser)

            if raw is None:
                return None, None, None

        sc, angle = estimate(raw)

        records.append((front_score(sc), angle))

        report(raw, sc, angle, f"SCAN {k}/{SCAN_STEPS}")

        if suitable_now(raw):

            ok, confirm = confirm_suitable(ser)

            if ok is None:
                return None, None, None

            raw = confirm

            if ok:
                return records, raw, k

    return records, raw, None


# ==========================================
# STEP 2: ALIGN
# Turn back to the best direction found.
# ==========================================

def align_to_best(ser, raw, best_k, best_score):

    # We are now at step SCAN_STEPS (a full circle).
    # Pick the shorter way round to step best_k.

    if best_k <= SCAN_STEPS / 2:
        direction = "right"
        steps = best_k
    else:
        direction = "left"
        steps = SCAN_STEPS - best_k

    target = 1.0 + ALIGN_MATCH * (best_score - 1.0)

    print(
        f"ALIGN: best light was {best_k} steps into "
        f"the scan -> turn {direction.upper()} "
        f"(about {steps} steps), "
        f"target front index {target:.2f}"
    )

    for i in range(steps + ALIGN_EXTRA_STEPS + 1):

        sc, angle = estimate(raw)

        if angle is None:
            angle = weak_front_angle(sc)

        if angle is not None and front_score(sc) >= target:
            print("FACING THE BEST LIGHT")
            return raw

        if i == steps + ALIGN_EXTRA_STEPS:
            break

        pulse(ser, turn_command(direction), TURN_PULSE)

        raw = measure(ser)

        if raw is None:
            return None

        sc, angle = estimate(raw)

        report(raw, sc, angle, f"ALIGNING {i + 1}")

    print("ALIGN: not exact - fine tuning while approaching")
    return raw


# ==========================================
# STEP 3: SEEK
# Fine-align and move forward until suitable.
# ==========================================

def approach(ser, raw, stats):

    turns = 0
    forwards = 0

    previous = front_raw(raw)
    was_aligned = False
    unclear_count = 0

    # Turn pulse shrinks every time the robot overshoots
    # (turns back the other way), so it settles on the light
    # instead of swinging left-right forever.
    turn_pulse = TURN_PULSE
    last_direction = None

    for _ in range(MAX_APPROACH_STEPS):

        sc, angle = estimate(raw)

        if angle is None:

            # Facing the light straight on gives a weak
            # contrast, so this is not a loss of the light.
            angle = weak_front_angle(sc)

            if angle is None:

                if was_aligned and unclear_count < 3:
                    unclear_count += 1
                    angle = 0.0
                else:
                    print("UNCLEAR LIGHT DIRECTION")
                    return "unclear", raw

        else:
            unclear_count = 0

        aligned = (
            max(sc["fl"], sc["fr"]) >= 0.86 * max(sc.values())
            and abs(angle) <= ALIGN_TOLERANCE_DEG
        )

        was_aligned = aligned

        # Suitable?  (confirmed by a second reading)

        if aligned and front_raw(raw) <= GOOD_FRONT_RAW:

            confirm = measure(ser)

            if confirm is None:
                return "sensor_error", None

            sc2, angle2 = estimate(confirm)

            if angle2 is None:
                angle2 = weak_front_angle(sc2)

            if (
                aligns(sc2, angle2)
                and front_raw(confirm) <= GOOD_FRONT_RAW
            ):
                print("SUITABLE LIGHT CONFIRMED")
                return "parked", confirm

            raw = confirm
            continue

        # Not facing the light -> turn toward it

        if not aligned:

            if turns >= MAX_TURNS:
                print("TURN LIMIT REACHED")
                return "limit", raw

            direction = "right" if angle > 0 else "left"
            command = turn_command(direction)

            if last_direction and direction != last_direction:
                turn_pulse = max(MIN_TURN_PULSE, turn_pulse * 0.6)

            last_direction = direction

            print(
                f"ALIGN {direction.upper()} "
                f"-> Arduino {command} "
                f"step {turns + 1}/{MAX_TURNS}"
            )

            pulse(ser, command, turn_pulse)

            turns += 1

            raw = measure(ser)

            if raw is None:
                return "sensor_error", None

            sc, angle = estimate(raw)

            report(raw, sc, angle, "ALIGNING")

            previous = front_raw(raw)
            continue

        # Facing the light, not bright enough -> forward

        if forwards >= MAX_FORWARD:
            print("FORWARD LIMIT REACHED")
            return "limit", raw

        print(f"FORWARD {forwards + 1}/{MAX_FORWARD}")

        pulse(ser, "F", FORWARD_PULSE)

        forwards += 1
        stats["forwards"] = forwards
        TRAVEL["steps"] += 1

        raw = measure(ser)

        if raw is None:
            return "sensor_error", None

        sc, angle = estimate(raw)

        report(raw, sc, angle, "APPROACHING")

        if front_raw(raw) >= previous + 35:
            print("FRONT LIGHT BECAME WEAKER")
            return "worse", raw

        previous = front_raw(raw)

    print("STEP LIMIT REACHED")
    return "limit", raw


# ==========================================
# FINISH: face the light precisely, move forward
# a little, stop.
# ==========================================

def fine_align(ser, raw):

    turn_len = max(MIN_TURN_PULSE, TURN_PULSE / 2.0)
    last_direction = None

    for _ in range(FINE_ALIGN_STEPS):

        sc, angle = estimate(raw)

        if angle is None:
            angle = weak_front_angle(sc)

        if angle is None or abs(angle) <= FINE_ALIGN_DEG:
            break

        direction = "right" if angle > 0 else "left"

        if last_direction and direction != last_direction:
            turn_len = max(MIN_TURN_PULSE, turn_len * 0.6)

        last_direction = direction

        print(f"FINE ALIGN {direction.upper()} ({angle:+.0f}deg)")

        pulse(ser, turn_command(direction), turn_len)

        new = measure(ser)

        if new is None:
            return None

        raw = new

    return raw


def finish_at_light(ser, raw, nudge):

    raw = fine_align(ser, raw)

    if raw is None:
        return "sensor_error", None

    if nudge:

        print(
            f"MOVING FORWARD A LITTLE "
            f"({FINAL_FORWARD_STEPS} steps), THEN STOP"
        )

        for _ in range(FINAL_FORWARD_STEPS):
            pulse(ser, "F", FORWARD_PULSE)
            TRAVEL["steps"] += 1

        send(ser, "S")

        after = measure(ser)

        if after is not None:
            raw = after

    print("SUITABLE LIGHT REACHED - STOPPED")

    return "parked", raw


# ==========================================
# ONE FULL LIGHT CHECK
# ==========================================

def search(ser, at_light):

    raw = measure(ser)

    if raw is None:
        return "sensor_error", None

    # 1) SCAN (stops early when a suitable light is ahead)

    records, raw, found = scan(ser, raw)

    if records is None:
        return "sensor_error", None

    if found is not None:

        print(
            f"SUITABLE LIGHT FOUND at scan step "
            f"{found}/{SCAN_STEPS}"
        )

        if found == 0 and at_light:
            print("ALREADY AT SUITABLE LIGHT - staying")
            return "parked", raw

        return finish_at_light(ser, raw, nudge=True)

    # No suitable light in a full circle: use the best direction

    best_k = max(
        range(len(records)),
        key=lambda k: records[k][0]
    )

    best_score = records[best_k][0]

    worst_score = min(r[0] for r in records)

    print(
        f"SCAN DONE: best front light at step "
        f"{best_k}/{SCAN_STEPS} "
        f"(front index {best_score:.2f})"
    )

    # A real light makes the front index RISE and FALL
    # as the robot turns. Flat readings = no light.
    if best_score - worst_score < SCAN_MIN_RISE:
        print("NO CLEAR LIGHT FOUND")
        return "no_light", raw

    # 2) ALIGN

    raw = align_to_best(ser, raw, best_k, best_score)

    if raw is None:
        return "sensor_error", None

    # 3) SEEK

    stats = {"forwards": 0}

    outcome, raw = approach(ser, raw, stats)

    if outcome == "parked":
        return finish_at_light(
            ser,
            raw,
            nudge=(stats["forwards"] == 0)
        )

    return outcome, raw


# ==========================================
# HELPER: turn test
# ==========================================

def run_turn_test():

    ser = None

    try:

        ser = serial.Serial(
            PORT,
            BAUD,
            timeout=0.4,
            write_timeout=0.5
        )

        time.sleep(2)

        send(ser, "S")

        print(
            f"\nMark where the robot faces NOW.\n"
            f"Turning {SCAN_STEPS} pulses of "
            f"{TURN_PULSE}s..."
        )

        time.sleep(3)

        for _ in range(SCAN_STEPS):
            pulse(ser, turn_command("right"), TURN_PULSE)

        print(
            "\nDone. Is it facing the SAME way again?"
            "\n  turned less than a full circle -> "
            "increase SCAN_STEPS"
            "\n  turned more than a full circle -> "
            "decrease SCAN_STEPS"
        )

    except KeyboardInterrupt:
        print("\nUser stop")

    finally:

        if ser is not None:

            try:
                send(ser, "S")
            except Exception:
                pass

            ser.close()


# ==========================================
# HELPER: measure REFERENCE_RAW
# ==========================================

def run_calibrate():

    ser = None

    try:

        ser = serial.Serial(
            PORT,
            BAUD,
            timeout=0.4,
            write_timeout=0.5
        )

        time.sleep(2)

        print(
            "\nPlace the robot where all 4 sensors get "
            "the SAME even light\n"
            "(for example under a white sheet / diffuse "
            "light) and keep it still.\n"
            "Measuring..."
        )

        raw = measure(ser, samples=20)

        if raw is None:
            print("No sensor data")
            return

        print("\nCopy this into the script:\n")
        print("REFERENCE_RAW = {")

        for d in DIRECTIONS:
            print(f'    "{d}": {raw[d]:.1f},')

        print("}")

    except KeyboardInterrupt:
        print("\nUser stop")

    finally:

        if ser is not None:
            ser.close()


# ==========================================
# MAIN PROGRAM
# ==========================================

def main():

    ser = None

    try:

        ser = serial.Serial(
            PORT,
            BAUD,
            timeout=0.4,
            write_timeout=0.5
        )

        time.sleep(2)

        send(ser, "S")

        print("LIGHT SEEKER | NATURAL LIGHT")
        print("Ctrl+C to stop")
        print(
            f"A full light check every "
            f"{CHECK_INTERVAL_SEC / 60:.0f} minutes"
        )
        print(
            "NOTE: GOOD_FRONT_RAW is experimental, "
            "not calibrated for plant needs"
        )

        check_no = 0
        next_check = time.monotonic()
        last_check_start = None
        saved = None
        at_light = False
        retry_pending = False

        while True:

            now = time.monotonic()

            if now < next_check:

                # ==============================
                # WAITING: stay still, keep an
                # eye on the light
                # ==============================

                remaining = next_check - now

                time.sleep(min(MONITOR_SEC, remaining))

                raw = measure(ser)

                if raw is None:
                    raw = wait_for_sensors(ser)

                gap = time.monotonic() - last_check_start

                if (
                    RECHECK_ON_LIGHT_CHANGE
                    and gap >= MIN_SEARCH_GAP_SEC
                    and changed_significantly(raw, saved)
                ):
                    reason = "light changed"

                else:

                    left = max(0.0, next_check - time.monotonic())

                    print(
                        f"WAITING: next check in "
                        f"{left / 60:.1f} min | "
                        f"front raw {front_raw(raw):.0f}"
                    )
                    continue

            else:
                reason = "retry" if retry_pending else "scheduled"
                retry_pending = False

            # ==================================
            # LIGHT CHECK
            # ==================================

            check_no += 1

            if reason != "retry":
                TRAVEL["steps"] = 0

            last_check_start = time.monotonic()
            next_check = last_check_start + CHECK_INTERVAL_SEC

            print(
                f"\n=== LIGHT CHECK #{check_no} "
                f"({reason}) ==="
            )

            outcome, end = search(ser, at_light)

            send(ser, "S")

            if outcome == "sensor_error":

                # Wait for the sensors, then retry now
                wait_for_sensors(ser)

                retry_pending = True
                next_check = time.monotonic()
                continue

            if (
                outcome in ("limit", "worse")
                or (
                    outcome != "parked"
                    and TRAVEL["steps"] >= MAX_TRAVEL_PER_CHECK
                )
            ):

                # Moved toward the best light it could find but it
                # never became "suitable". Do NOT walk forever:
                # stop here and try again at the next check.

                at_light = False
                saved = end

                print(
                    f"RESULT: {outcome.upper()} - this is the best "
                    f"light reachable now. STOPPED, next check in "
                    f"{CHECK_INTERVAL_SEC / 60:.0f} min"
                )

                continue

            if outcome != "parked":

                at_light = False

                if outcome == "no_light":
                    print(
                        f"NO LIGHT YET - searching again in "
                        f"{NO_LIGHT_PAUSE_SEC:.0f}s"
                    )
                    time.sleep(NO_LIGHT_PAUSE_SEC)
                else:
                    print(
                        f"RESULT: {outcome.upper()} - not at a "
                        f"suitable light yet, searching again"
                    )
                    time.sleep(RETRY_DELAY_SEC)

                retry_pending = True
                next_check = time.monotonic()
                continue

            at_light = True

            saved = end

            print(
                f"RESULT: {outcome.upper()} | "
                f"next check in "
                f"{CHECK_INTERVAL_SEC / 60:.0f} min"
            )

    except KeyboardInterrupt:

        print("\nUser stop")

    except Exception as exc:

        print("ERROR:", exc)

    finally:

        if ser is not None:

            try:
                send(ser, "S")
            except Exception:
                pass

            ser.close()

        print("Motors stop command sent")


if __name__ == "__main__":

    if "--calibrate" in sys.argv:
        run_calibrate()

    elif "--turn-test" in sys.argv:
        run_turn_test()

    else:
        main()