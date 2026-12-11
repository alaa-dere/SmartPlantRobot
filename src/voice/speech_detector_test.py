from src.voice.speech_detector import SmartSpeechDetector


def make_detector():

    detector = SmartSpeechDetector(chunk_ms=20)

    detector.calibrate([20] * 30)

    return detector


tests = []


detector = make_detector()

result = detector.process(20)

tests.append((
    "Background noise",
    result == "WAITING"
))


detector = make_detector()

detector.process(200)
result = detector.process(20)

tests.append((
    "Reject isolated noise",
    result == "WAITING"
    and not detector.speech_started
))


detector = make_detector()

detector.process(200)
detector.process(210)
result = detector.process(190)

tests.append((
    "Detect speech start",
    result == "SPEECH_START"
))


detector = make_detector()

for _ in range(3):
    detector.process(200)

result = detector.process(45)

tests.append((
    "Preserve quieter speech",
    result == "VOICE"
))


detector = make_detector()

for _ in range(3):
    detector.process(200)

for _ in range(50):
    detector.process(10)

tests.append((
    "Detect one second silence",
    detector.silence_duration_ms() == 1000
))


detector = make_detector()

for _ in range(3):
    detector.process(200)

detector.process(10)
detector.process(10)
detector.process(200)

tests.append((
    "Reset silence during speech",
    detector.silence_duration_ms() == 0
))


detector = make_detector()

detector.calibrate([50] * 30)

tests.append((
    "Adaptive thresholds",
    detector.start_threshold == 150
    and detector.continue_threshold == 90
))


detector = make_detector()

for _ in range(3):
    detector.process(200)

detector.reset()

tests.append((
    "Reset detector",
    not detector.speech_started
    and detector.consecutive_voice == 0
))


print("\n===== SMART SPEECH DETECTION TESTS =====\n")

passed = 0

for name, success in tests:

    print(
        name,
        ":",
        "PASS" if success else "FAIL"
    )

    if success:
        passed += 1

print(f"\nRESULT: {passed}/{len(tests)} PASS")

assert passed == len(tests)
