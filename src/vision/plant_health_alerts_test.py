from plant_health_alerts import PlantHealthAlerts


engine = PlantHealthAlerts()


def make_result(overall, metrics, status="SUCCESS"):

    return {
        "status": status,
        "overall_trend": overall,
        "days_with_data": (
            5 if status == "SUCCESS" else 1
        ),
        "metrics": metrics
    }


cases = [

    (
        "Increasing Yellowing",
        make_result("DECLINING", {
            "yellow": {
                "trend": "INCREASING",
                "change": 5.0
            }
        }),
        "INCREASING_YELLOWING"
    ),

    (
        "Increasing Browning",
        make_result("DECLINING", {
            "brown": {
                "trend": "INCREASING",
                "change": 3.0
            }
        }),
        "INCREASING_BROWNING"
    ),

    (
        "Decreasing Green",
        make_result("DECLINING", {
            "green": {
                "trend": "DECREASING",
                "change": -6.0
            }
        }),
        "DECREASING_GREEN"
    ),

    (
        "Increasing Spots",
        make_result("DECLINING", {
            "spot_area": {
                "trend": "INCREASING",
                "change": 0.8
            }
        }),
        "INCREASING_SPOTS"
    ),

    (
        "Fluctuating Measurements",
        make_result("FLUCTUATING", {}),
        "UNSTABLE_MEASUREMENTS"
    ),

    (
        "Stable Measurements",
        make_result("STABLE", {}),
        "NO_ALERTS"
    ),

    (
        "Improving Measurements",
        make_result("IMPROVING", {
            "green": {
                "trend": "INCREASING",
                "change": 4.0
            }
        }),
        "NO_ALERTS"
    ),

    (
        "Insufficient Data",
        make_result(
            "INSUFFICIENT_DATA",
            {},
            "INSUFFICIENT_DATA"
        ),
        "INSUFFICIENT_DATA"
    )
]


passed = 0

print("\n===== HEALTH ALERT TESTS =====\n")

for name, data, expected in cases:

    result = engine.generate(data)

    codes = [
        alert["code"]
        for alert in result["alerts"]
    ]

    actual = (
        codes[0]
        if codes
        else result["status"]
    )

    success = actual == expected

    if success:
        passed += 1

    print("Test:", name)
    print("Expected:", expected)
    print("Actual:", actual)
    print("Result:", "PASS" if success else "FAIL")
    print("-" * 40)


print(f"\nPassed: {passed}/{len(cases)}")

print("\nHEALTH ALERT TESTS COMPLETED")

assert passed == len(cases), "Some tests failed"
