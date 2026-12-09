from src.ai.data_freshness import DataFreshness

engine = DataFreshness()

cases = [
    (0, "FRESH"),
    (30, "FRESH"),
    (59.99, "FRESH"),
    (60, "RECENT"),
    (720, "RECENT"),
    (1439.99, "RECENT"),
    (1440, "STALE"),
    (2880, "STALE"),
    (4319.99, "STALE"),
    (4320, "OUTDATED"),
    (10080, "OUTDATED"),
    (None, "UNKNOWN"),
    (-10, "UNKNOWN"),
    ("unknown", "UNKNOWN"),
    (float("nan"), "UNKNOWN"),
    (float("inf"), "UNKNOWN"),
    (True, "UNKNOWN")
]

passed = 0

print("\n===== DATA FRESHNESS TEST =====")

for age, expected in cases:

    result = engine.evaluate(age)

    actual = result["status"]

    expected_rescan = expected in (
        "STALE", "OUTDATED", "UNKNOWN"
    )

    success = (
        actual == expected
        and result["rescan_recommended"] == expected_rescan
    )

    passed += int(success)

    print("Age:", age)
    print("Expected:", expected)
    print("Actual:", actual)
    print("Rescan:", result["rescan_recommended"])
    print("Result:", "PASS" if success else "FAIL")
    print("-" * 40)

print(f"\nFINAL RESULT: {passed}/{len(cases)} PASS")

assert passed == len(cases)
