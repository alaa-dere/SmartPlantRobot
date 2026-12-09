import json

from datetime import datetime, timedelta
from plant_health_trends import PlantHealthTrends


class TestTrends(PlantHealthTrends):

    def __init__(self, records):

        self.test_records = records

    def load_records(self, days=7):

        return self.test_records


def create_records(values):

    records = []

    for i, yellow in enumerate(values):

        timestamp = (
            datetime.now()
            - timedelta(days=len(values) - i - 1)
        ).isoformat()

        records.append({

            "timestamp": timestamp,

            "green": 95 - yellow,

            "yellow": yellow,

            "brown": 1.0,

            "dark": 1.0,

            "spot_count": 5,

            "spot_area": 0.3,

            "report_json": json.dumps({
                "scan_method":
                    "MULTI_FRAME_MEDIAN_SELECTION",
                "frames_analyzed": 5
            })
        })

    return records


cases = [

    (
        "Improving",
        [9.0, 7.0, 5.0, 3.0, 1.0],
        "IMPROVING"
    ),

    (
        "Declining",
        [1.0, 3.0, 5.0, 7.0, 9.0],
        "DECLINING"
    ),

    (
        "Stable",
        [1.0, 1.2, 1.1, 1.3, 1.2],
        "STABLE"
    ),

    (
        "Fluctuating",
        [1.0, 7.0, 2.0, 8.0, 1.0],
        "FLUCTUATING"
    ),

    (
        "Insufficient Data",
        [1.0, 2.0],
        "INSUFFICIENT_DATA"
    ),

    (
        "No Data",
        [],
        "INSUFFICIENT_DATA"
    )
]


passed = 0

print("\n===== HEALTH TREND TESTS =====\n")

for name, values, expected in cases:

    records = create_records(values)

    analyzer = TestTrends(records)

    result = analyzer.analyze(days=7)

    actual = result["overall_trend"]

    success = actual == expected

    if success:
        passed += 1

    print("Test:", name)
    print("Expected:", expected)
    print("Actual:", actual)
    print("Result:", "PASS" if success else "FAIL")
    print("-" * 40)


print(
    f"\nPassed: {passed}/{len(cases)}"
)

print("\nHEALTH TREND TESTS COMPLETED")

assert passed == len(cases), "Some tests failed"
