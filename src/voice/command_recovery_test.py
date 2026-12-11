from src.voice.voice_command_router import VoiceCommandRouter


router = VoiceCommandRouter()

tests = [

    ("scan your leaves", "SCAN_PLANT"),

    ("scan your leafs", "SCAN_PLANT"),

    ("scan the leaves", "SCAN_PLANT"),

    ("scan your leaves please", "SCAN_PLANT"),

    ("Hey Leafy, scan the plant", "SCAN_PLANT"),

    ("turn on monitoring", "START_MONITORING"),

    ("turn off monitoring", "STOP_MONITORING"),

    ("is monitoring active", "MONITORING_STATUS"),

    ("does your camera work", "CAMERA_STATUS"),

    ("can you see me now", "PERSON_PRESENT"),

    ("how many faces can you see", "PERSON_COUNT"),

    ("when was the last scan", "LAST_SCAN"),

    ("do not scan your leaves", None),

    ("do not start monitoring", None),

    ("why should I stop monitoring", None),

    ("what is photosynthesis", None),

    ("tell me a joke", None),

    ("are your leaves green", None),

    ("check your soil moisture", None),

    ("can your leaves", None)
]

passed = 0

print("\n===== COMMAND RECOVERY TESTS =====\n")

for question, expected in tests:

    actual = router.detect(question)

    success = actual == expected

    print("Question:", question)
    print("Expected:", expected)
    print("Actual:", actual)

    print(
        "Result:",
        "PASS" if success else "FAIL"
    )

    print("-" * 40)

    if success:
        passed += 1

print(
    f"\nRESULT: {passed}/{len(tests)} PASS"
)

assert passed == len(tests)
