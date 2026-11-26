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
#   python3 natural_light_seeker.py --watch
# ==========================================

PORT = "/dev/ttyUSB0"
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
# (relative: best must be this much brighter than the worst)
SCAN_MIN_RISE_REL = 0.03

ALIGN_MATCH = 0.85

# Stop scanning the moment the light is straight AHEAD
# (within FACING_OK_DEG) and clearly brighter than the darkest
# side seen so far (by PEAK_RISE). No full circle needed.
PEAK_RISE = 0.08
ALIGN_EXTRA_STEPS = 6

# No light at all (dark room): rest this long, then
# search again. It NEVER gives up.
NO_LIGHT_PAUSE_SEC = 5.0

# Search failed for another reason: retry after this
RETRY_DELAY_SEC = 3.0

# When suitable light is found: face it precisely,
# drive forward a little, then stop.
FINAL_FORWARD_STEPS = 6

# Total forward pulses allowed per light check (including
# retries). Safety: no obstacle sensors, so it can never
# walk on forever. When used up it STOPS and waits.
MAX_TRAVEL_PER_CHECK = 40

TRAVEL = {"steps": 0}

# Re-centering (turn toward the brighter side):
RECENTER_MAX_STEPS = 5
RECENTER_GAIN_DEG = 3     # a turn must bring the light 3 deg closer
FACING_OK_DEG = 15        # light within 15 deg of the front = facing it
RECENTER_TRIGGER_DEG = 30 # while walking: light further than this -> re-center
LOST_DEG = 120            # light this far off (behind) = lost it
MAX_RECENTERS = 12

# Walking toward the light: it walks at least MIN_FORWARD_STEPS,
# then stops when it has gone PLATEAU_STEPS steps without the
# front getting brighter ("this is the best spot").
MIN_FORWARD_STEPS = 6
PLATEAU_STEPS = 4
PLATEAU_GAIN = 0.02

# ==========================================
# MOTOR SETTINGS
# ==========================================

TURN_PULSE = 0.16
MIN_TURN_PULSE = 0.12
FORWARD_PULSE = 0.40
SETTLE = 0.20

# Limits PER CHECK (safety: no obstacle sensors)
MAX_TURNS = 40
MAX_FORWARD = 30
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

def light_info(raw):
    """(front index, degrees off the front or None, signal strength)"""

    sc = scores(raw)

    x = (sc["fr"] + sc["br"]) - (sc["fl"] + sc["bl"])
    y = (sc["fl"] + sc["fr"]) - (sc["bl"] + sc["br"])

    norm = math.hypot(x, y)

    mis = None

    if norm >= 0.05:
        mis = abs(math.degrees(math.atan2(x, y)))

    return front_score(sc), mis, norm


def warn_if_flat(records):
    """Readings that barely change while the robot turns mean
    either the robot is NOT really rotating, or the sensors all
    see the same light (no shading between them)."""

    recent = records[-12:]

    if len(recent) < 8:
        return

    flat = True

    for d in DIRECTIONS:

        values = [r[4][d] for r in recent]

        if max(values) / max(min(values), 0.01) >= 1.25:
            flat = False

    if flat:
        print(
            "WARNING: the LDR readings barely changed while turning. "
            "Either the robot is not really rotating "
            "(try a longer TURN_PULSE / check the motors), or all "
            "4 sensors see the same light (add dividers/tubes "
            "between them). Use:  --watch  to check."
        )


def scan(ser, first):
    """Returns (records, raw, found_step, ahead).

    found_step: a suitable light is already straight ahead.
    ahead: True when it stopped because the light is ahead."""

    raw = first
    records = []

    run_min = None

    for k in range(SCAN_STEPS + 1):

        if k > 0:

            pulse(ser, turn_command("right"), TURN_PULSE)

            raw = measure(ser)

            if raw is None:
                return None, None, None, None

        sc, angle = estimate(raw)

        fs, mis, norm = light_info(raw)

        records.append((fs, angle, mis, norm, sc))

        report(raw, sc, angle, f"SCAN {k}/{SCAN_STEPS}")

        before_min = run_min

        if run_min is None or fs < run_min:
            run_min = fs

        if suitable_now(raw):

            ok, confirm = confirm_suitable(ser)

            if ok is None:
                return None, None, None, None

            raw = confirm

            if ok:
                return records, raw, k, False

        # Light straight ahead and clearly brighter than elsewhere?

        if (
            before_min is not None
            and mis is not None
            and norm >= 0.08
            and mis <= FACING_OK_DEG
            and fs >= before_min * (1.0 + PEAK_RISE)
        ):

            confirm = measure(ser)

            if confirm is None:
                return None, None, None, None

            fs2, mis2, norm2 = light_info(confirm)

            if mis2 is not None and mis2 <= FACING_OK_DEG + 10:

                print(
                    f"LIGHT STRAIGHT AHEAD ({mis2:.0f}deg) "
                    f"- stop scanning"
                )

                return records, confirm, None, True

            raw = confirm

    return records, raw, None, False


# ==========================================
# STEP 2: ALIGN
# Turn back to the best direction found.
# ==========================================

def align_to_best(ser, raw, best_k):

    # We are now at step SCAN_STEPS (a full circle).
    # Pick the shorter way round to step best_k.

    if best_k <= SCAN_STEPS / 2:
        direction = "right"
        steps = best_k
    else:
        direction = "left"
        steps = SCAN_STEPS - best_k

    print(
        f"ALIGN: light was straight ahead {best_k} steps into "
        f"the scan -> turn {direction.upper()} "
        f"(about {steps} steps)"
    )

    for i in range(steps + 1):

        fs, mis, norm = light_info(raw)

        if mis is not None and mis <= FACING_OK_DEG:
            print("FACING THE LIGHT")
            return raw

        if i == steps:
            break

        pulse(ser, turn_command(direction), TURN_PULSE)

        raw = measure(ser)

        if raw is None:
            return None

        sc, angle = estimate(raw)

        report(raw, sc, angle, f"ALIGNING {i + 1}")

    print("ALIGN: not exact - fine tuning while walking")
    return raw


# ==========================================
# FRONT BRIGHTNESS INDEX (no direction sign needed)
# ==========================================

def front_fs(raw):
    return front_score(scores(raw))


# ==========================================
# HOW FAR OFF-CENTER IS THE LIGHT? (degrees, no sign)
# 0 = straight ahead, 180 = behind. None = unknown.
# ==========================================

def misalign(raw):

    sc = scores(raw)

    x = (sc["fr"] + sc["br"]) - (sc["fl"] + sc["bl"])
    y = (sc["fl"] + sc["fr"]) - (sc["bl"] + sc["br"])

    if math.hypot(x, y) < 0.03:
        return None

    return abs(math.degrees(math.atan2(x, y)))


# ==========================================
# RE-CENTER: make the light come straight ahead.
# It tries a turn and keeps it only if the light moved
# closer to the front. It does NOT rely on the left/right
# sign of the sensors, so it still works if they are
# swapped or the motor directions are reversed.
# It does nothing when the light is already ahead.
# ==========================================

def recenter(ser, raw, max_steps=RECENTER_MAX_STEPS):

    best = misalign(raw)

    if best is None or best <= FACING_OK_DEG:
        return raw

    for direction, back in (("right", "left"), ("left", "right")):

        moved = 0

        while moved < max_steps:

            pulse(ser, turn_command(direction), TURN_PULSE)

            new = measure(ser)

            if new is None:
                return None

            mis = misalign(new)

            if mis is not None and mis < best - RECENTER_GAIN_DEG:

                best = mis
                raw = new
                moved += 1

                print(
                    f"RECENTER {direction.upper()}: light is now "
                    f"{mis:.0f}deg off the front"
                )

                if best <= FACING_OK_DEG:
                    return raw

            else:

                # Not better -> undo this turn
                pulse(ser, turn_command(back), TURN_PULSE)

                new = measure(ser)

                if new is None:
                    return None

                raw = new
                break

        if moved > 0:
            return raw

    return raw


# ==========================================
# STEP 3: SEEK
# Walk toward the light. After every step, if the front
# got weaker, re-center. Stop as soon as the front light
# is bright enough.
# ==========================================

def approach(ser, raw, stats):

    forwards = 0
    recenters = 0

    raw = recenter(ser, raw)

    if raw is None:
        return "sensor_error", None

    best_fs = front_fs(raw)
    since_best = 0

    for _ in range(MAX_APPROACH_STEPS):

        # Bright enough?  (confirmed by a second reading)

        if front_raw(raw) <= GOOD_FRONT_RAW:

            confirm = measure(ser)

            if confirm is None:
                return "sensor_error", None

            if front_raw(confirm) <= GOOD_FRONT_RAW:
                print("SUITABLE LIGHT CONFIRMED")
                return "parked", confirm

            raw = confirm
            continue

        # Walked enough and it is not getting brighter -> stop here

        if (
            forwards >= MIN_FORWARD_STEPS
            and since_best >= PLATEAU_STEPS
        ):
            mis_stop = misalign(raw)

            if mis_stop is not None and mis_stop > 60:
                print("LIGHT IS NOT AHEAD ANYMORE - searching again")
                return "worse", raw

            print(
                "NO BRIGHTER LIGHT AHEAD - "
                "this is the best spot, STOPPED"
            )
            return "parked", raw

        if forwards >= MAX_FORWARD:
            print("FORWARD LIMIT REACHED")
            return "limit", raw

        # Face the light BEFORE walking (not 50 degrees sideways)

        mis_now = misalign(raw)

        if (
            mis_now is not None
            and mis_now > RECENTER_TRIGGER_DEG
            and recenters < MAX_RECENTERS
        ):

            recenters += 1

            print(
                f"LIGHT IS {mis_now:.0f}deg OFF THE FRONT - "
                f"turning to face it first"
            )

            raw = recenter(ser, raw)

            if raw is None:
                return "sensor_error", None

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

        fs = front_fs(raw)

        if fs > best_fs * (1.0 + PLATEAU_GAIN):
            best_fs = fs
            since_best = 0
        else:
            since_best += 1

        mis = misalign(raw)

        if (
            front_raw(raw) > GOOD_FRONT_RAW
            and mis is not None
            and mis > RECENTER_TRIGGER_DEG
        ):

            print(
                f"LIGHT IS {mis:.0f}deg OFF THE FRONT - re-centering"
            )

            recenters += 1

            if recenters > MAX_RECENTERS:
                print("TOO MANY RE-CENTERS")
                return "limit", raw

            if mis > LOST_DEG:
                print("LOST THE LIGHT (it is behind)")
                return "worse", raw

            raw = recenter(ser, raw)

            if raw is None:
                return "sensor_error", None

    print("STEP LIMIT REACHED")
    return "limit", raw


# ==========================================
# FINISH: face the light, move forward a little, stop.
# ==========================================

def finish_at_light(ser, raw, nudge):

    if nudge:

        raw = recenter(ser, raw, max_steps=2)

        if raw is None:
            return "sensor_error", None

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

    records, raw, found, ahead = scan(ser, raw)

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

    if ahead:

        # Light found straight ahead without a full circle:
        # walk toward it now.

        stats = {"forwards": 0}

        outcome, raw = approach(ser, raw, stats)

        if outcome == "parked":
            return finish_at_light(
                ser,
                raw,
                nudge=(stats["forwards"] == 0)
            )

        return outcome, raw

    # No peak / full circle: use the best direction

    warn_if_flat(records)

    # Full circle done without the light ever being straight ahead
    # with a clear rise. Pick the step where the light was closest
    # to the front, among the steps where the front was brighter.

    fronts = [r[0] for r in records]

    low = min(fronts)
    high = max(fronts)

    rise = (high - low) / max(low, 0.01)

    print(
        f"SCAN DONE: front index from {low:.2f} to {high:.2f} "
        f"({rise * 100:.0f}% difference)"
    )

    if rise < SCAN_MIN_RISE_REL:
        print("NO CLEAR LIGHT FOUND")
        return "no_light", raw

    candidates = [
        k for k, r in enumerate(records)
        if r[2] is not None
        and r[0] >= low * (1.0 + PEAK_RISE)
    ]

    if candidates:
        best_k = min(candidates, key=lambda k: records[k][2])
    else:
        best_k = max(range(len(fronts)), key=lambda k: fronts[k])

    print(f"BEST DIRECTION: step {best_k}/{SCAN_STEPS}")

    # 2) ALIGN

    raw = align_to_best(ser, raw, best_k)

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
# HELPER: live readings (no motors)
# Turn the robot BY HAND or move a flashlight around it
# and watch whether the 4 sensors react differently.
# ==========================================

def run_watch():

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
            "\nLIVE READINGS (motors off). Move a flashlight "
            "around the robot or turn it by hand.\n"
            "Ctrl+C to stop.\n"
        )

        while True:

            raw = measure(ser, samples=2)

            if raw is None:
                print("NO SENSOR DATA")
                continue

            sc, angle = estimate(raw)

            label = "UNCLEAR" if angle is None else f"{angle:+.0f}deg"

            print(
                f"RAW FL:{raw['fl']:4.0f} FR:{raw['fr']:4.0f} "
                f"BL:{raw['bl']:4.0f} BR:{raw['br']:4.0f} | "
                f"INDEX FL:{sc['fl']:.2f} FR:{sc['fr']:.2f} "
                f"BL:{sc['bl']:.2f} BR:{sc['br']:.2f} | "
                f"light: {label}"
            )

    except KeyboardInterrupt:
        print("\nUser stop")

    finally:

        if ser is not None:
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

                # Parked at a good spot and the light has not changed:
                # no need to turn around at all.
                if (
                    reason == "scheduled"
                    and at_light
                    and saved is not None
                ):

                    raw = measure(ser)

                    if raw is None:
                        raw = wait_for_sensors(ser)

                    if not changed_significantly(raw, saved):

                        print(
                            "LIGHT UNCHANGED - staying here, "
                            f"next check in "
                            f"{CHECK_INTERVAL_SEC / 60:.0f} min"
                        )

                        next_check = (
                            time.monotonic() + CHECK_INTERVAL_SEC
                        )
                        last_check_start = time.monotonic()

                        continue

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
                outcome == "limit"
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

    elif "--watch" in sys.argv:
        run_watch()

    elif "--turn-test" in sys.argv:
        run_turn_test()

    else:
        main()