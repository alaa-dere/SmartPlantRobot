from src.ai.visual_response import VisualResponseEngine

engine = VisualResponseEngine()

yellow_alert = {
    "message": "Yellow coloration is increasing.",
    "recommendation": "Inspect the leaves and check watering conditions."
}

brown_alert = {
    "message": "Brown coloration is increasing.",
    "recommendation": "Inspect damaged leaf regions."
}

cases = [
    (
        "Single Alert",
        {
            "alert_count": 1,
            "alerts": [yellow_alert]
        },
        [
            "1 trend-based",
            yellow_alert["message"],
            yellow_alert["recommendation"],
            "do not confirm a disease"
        ]
    ),
    (
        "Multiple Alerts",
        {
            "alert_count": 2,
            "alerts": [yellow_alert, brown_alert]
        },
        [
            "2 trend-based",
            yellow_alert["message"],
            brown_alert["message"],
            yellow_alert["recommendation"],
            brown_alert["recommendation"]
        ]
    ),
    (
        "Missing Alert Details",
        {
            "alert_count": 1,
            "alerts": []
        },
        [
            "1 trend-based",
            "closer inspection"
        ]
    ),
    (
        "No Alerts",
        {
            "status": "NO_ALERTS",
            "alert_count": 0,
            "alerts": []
        },
        ["No trend-based"]
    ),
    (
        "Insufficient Data",
        {
            "status": "INSUFFICIENT_DATA",
            "alert_count": 0,
            "alerts": []
        },
        ["don't have enough"]
    )
]

passed = 0

print("\n===== ALERT DETAILS TEST =====")

for name, alerts, expected in cases:

    vision = {
        "available": True,
        "health_alerts": alerts
    }

    answer = engine.answer(
        "HEALTH_ALERTS",
        vision
    )

    success = all(
        item.lower() in answer.lower()
        for item in expected
    )

    passed += int(success)

    print("\nTest:", name)
    print("Answer:", answer)
    print("Result:", "PASS" if success else "FAIL")
    print("-" * 50)

print(f"\nFINAL RESULT: {passed}/{len(cases)} PASS")

assert passed == len(cases)
