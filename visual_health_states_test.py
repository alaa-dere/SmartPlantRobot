from copy import deepcopy
from src.ai.visual_response import VisualResponseEngine

engine = VisualResponseEngine()

base = {
    "available": True,
    "visible_foliage": {
        "green_percentage": 92.84,
        "yellow_percentage": 0.0,
        "brown_percentage": 0.0
    },
    "possible_spots": 7,
    "scan_age_minutes": 20
}

cases = [
    ("Improving", "HEALTH_TREND",
     {"overall_trend": "IMPROVING"}, {}, "improving"),

    ("Stable", "HEALTH_TREND",
     {"overall_trend": "STABLE"}, {}, "stable"),

    ("Declining", "HEALTH_TREND",
     {"overall_trend": "DECLINING"}, {}, "declining"),

    ("Fluctuating", "HEALTH_TREND",
     {"overall_trend": "FLUCTUATING"}, {}, "fluctuating"),

    ("Insufficient Data", "HEALTH_TREND",
     {"status": "INSUFFICIENT_DATA",
      "days_with_data": 1,
      "minimum_required_days": 3},
     {}, "don't have enough"),

    ("No Alerts", "HEALTH_ALERTS", {},
     {"status": "NO_ALERTS", "alert_count": 0},
     "no trend-based"),

    ("Active Alerts", "HEALTH_ALERTS", {},
     {"alert_count": 3},
     "3 trend-based"),

    ("Insufficient Alert Data", "HEALTH_ALERTS", {},
     {"status": "INSUFFICIENT_DATA", "alert_count": 0},
     "don't have enough"),

    ("Trend Error", "HEALTH_TREND",
     {"status": "ERROR"}, {}, "unavailable"),

    ("Alert Error", "HEALTH_ALERTS", {},
     {"status": "ERROR"}, "unavailable"),

    ("Monitoring History", "MONITORING_HISTORY",
     {"days_with_data": 3, "eligible_scans": 12},
     {}, "12 eligible health scans")
]

passed = 0

print("\n===== VISUAL HEALTH STATES TEST =====")

for name, intent, trends, alerts, expected in cases:

    vision = deepcopy(base)

    vision["health_trends"] = trends
    vision["health_alerts"] = alerts

    answer = engine.answer(intent, vision)

    success = (
        isinstance(answer, str)
        and expected.lower() in answer.lower()
    )

    passed += int(success)

    print("\nTest:", name)
    print("Answer:", answer)
    print("Result:", "PASS" if success else "FAIL")
    print("-" * 50)

answer = engine.answer(
    "VISUAL_HEALTH",
    {"available": False}
)

success = (
    isinstance(answer, str)
    and "don't have a saved visual scan" in answer.lower()
)

passed += int(success)

print("\nTest: No Saved Scans")
print("Answer:", answer)
print("Result:", "PASS" if success else "FAIL")

total = len(cases) + 1

print(f"\nFINAL RESULT: {passed}/{total} PASS")

assert passed == total, "Some tests failed"
