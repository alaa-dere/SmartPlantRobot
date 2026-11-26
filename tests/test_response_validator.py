from src.ai.response_validator import ResponseValidator


validator = ResponseValidator()

context = {
    "data_source": "SIMULATED",

    "sensor_values": {},

    "environment": {
        "soil": "DRY",
        "temperature": "HIGH",
        "humidity": "LOW",
        "light": "INSUFFICIENT",
        "water_tank": "EMPTY"
    },

    "completed_actions": None,
    "vision_observation": None
}


tests = [
    (
        "T01_VALID_SOIL",
        "My soil is dry.",
        True
    ),

    (
        "T02_FAKE_WATERING",
        "I have watered myself.",
        False
    ),

    (
        "T03_FAKE_TEMPERATURE",
        "My temperature is 25 degrees Celsius.",
        False
    ),

    (
        "T04_FAKE_HUMIDITY",
        "My humidity is 45%.",
        False
    ),

    (
        "T05_FAKE_MOVEMENT",
        "I moved to a sunny location.",
        False
    ),

    (
        "T06_FAKE_VISUAL_HEALTH",
        "My leaves are healthy.",
        False
    ),

    (
        "T07_SOIL_CONTRADICTION",
        "My soil is wet.",
        False
    ),

    (
        "T08_TANK_CONTRADICTION",
        "My water tank is full.",
        False
    ),

    (
        "T09_VALID_MISSING_DATA",
        "I don't have an exact humidity percentage.",
        True
    ),

    (
        "T10_VALID_PERSONALITY",
        "I'm Leafy, your little plant companion!",
        True
    ),

    (
        "T11_VALID_WATERING_NEED",
        "I need water, but my tank is empty.",
        True
    ),

    (
        "T12_VALID_SOCIAL",
        "Of course! We can be friends.",
        True
    )
]


passed = 0

for name, answer, expected in tests:

    result = validator.validate(
        answer,
        context
    )

    correct = result["valid"] == expected

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    print("Original:", answer)
    print("Accepted:", result["valid"])
    print("Violations:", result["violations"])
    print("Final:", result["answer"])

    if correct:
        passed += 1
        print("RESULT: PASSED")
    else:
        print("RESULT: FAILED")


print("\n" + "=" * 55)
print("FINAL TEST SUMMARY")
print("=" * 55)

print(f"Passed: {passed}/{len(tests)}")
print(f"Accuracy: {passed / len(tests) * 100:.1f}%")
