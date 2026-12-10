from src.voice.voice_command_router import VoiceCommandRouter

router = VoiceCommandRouter()

tests = [
    ("Scan your leaves", "SCAN_PLANT"),
    ("Leafy, scan your leaves", "SCAN_PLANT"),
    ("Can you check your leaves?", "SCAN_PLANT"),
    ("Please scan your leaves", "SCAN_PLANT"),
    ("Start monitoring", "START_MONITORING"),
    ("Stop monitoring", "STOP_MONITORING"),
    ("Are you monitoring?", "MONITORING_STATUS"),
    ("Can you see me?", "PERSON_PRESENT"),
    ("How many people can you see?", "PERSON_COUNT"),
    ("Is your camera working?", "CAMERA_STATUS"),
    ("When was your last scan?", "LAST_SCAN"),
    ("Do you have yellow leaves?", None),
    ("Do you need water?", None),
    ("Who are you?", None),
    ("Do not scan your leaves", None),
    ("Do not start monitoring", None),
    ("Do you have dark spots?", None),
    ("How is your plant health?", None)
]

passed = 0

for text, expected in tests:

    actual = router.detect(text)

    success = actual == expected

    passed += int(success)

    print("\nCommand:", text)
    print("Expected:", expected)
    print("Actual:", actual)
    print("PASS" if success else "FAIL")

print(f"\nRESULT: {passed}/{len(tests)}")

assert passed == len(tests)

print("COMMAND ROUTING: PASS")
