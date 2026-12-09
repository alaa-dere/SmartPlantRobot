import json

from datetime import datetime
if __package__:
    from .plant_health_trends import PlantHealthTrends
else:
    from plant_health_trends import PlantHealthTrends


class PlantHealthAlerts:

    def __init__(self):

        self.trends = PlantHealthTrends()

    def generate(self, trend_result=None):

        if trend_result is None:

            trend_result = self.trends.analyze(days=7)

        result = {

            "plant_name": "Pothos",

            "timestamp": datetime.now().isoformat(),

            "status": "SUCCESS",

            "overall_trend": trend_result[
                "overall_trend"
            ],

            "days_with_data": trend_result[
                "days_with_data"
            ],

            "alert_count": 0,

            "alerts": [],

            "limitations": [
                "Based on visible foliage trends only",
                "Experimental alert thresholds",
                "Disease diagnosis is not confirmed",
                "Sensor data is not evaluated"
            ]
        }

        if trend_result["status"] != "SUCCESS":

            result["status"] = "INSUFFICIENT_DATA"

            result["message"] = (
                "More daily scans are required "
                "before generating trend-based alerts."
            )

            return result

        metrics = trend_result["metrics"]

        alerts = []

        rules = [

            (
                "yellow",
                "INCREASING",
                "INCREASING_YELLOWING",
                "Increasing yellow coloration detected.",
                "Inspect watering and lighting conditions."
            ),

            (
                "brown",
                "INCREASING",
                "INCREASING_BROWNING",
                "Increasing brown areas detected.",
                "Inspect leaves for visible damage."
            ),

            (
                "green",
                "DECREASING",
                "DECREASING_GREEN",
                "Visible green coloration is decreasing.",
                "Review plant growing conditions."
            ),

            (
                "spot_area",
                "INCREASING",
                "INCREASING_SPOTS",
                "Possible spot coverage is increasing.",
                "Inspect possible spots manually."
            )
        ]

        for (
            metric,
            expected_trend,
            code,
            message,
            recommendation
        ) in rules:

            data = metrics.get(metric)

            if data is None:
                continue

            if data["trend"] != expected_trend:
                continue

            alerts.append({

                "code": code,

                "level": "WARNING",

                "metric": metric,

                "change": data["change"],

                "unit": "percentage_points",

                "message": message,

                "recommendation": recommendation
            })

        if (
            trend_result["overall_trend"]
            == "FLUCTUATING"
        ):

            alerts.append({

                "code": "UNSTABLE_MEASUREMENTS",

                "level": "INFO",

                "message": (
                    "Visual measurements are fluctuating."
                ),

                "recommendation": (
                    "Keep lighting, camera angle and "
                    "visible leaves consistent."
                )
            })

        result["alerts"] = alerts

        result["alert_count"] = len(alerts)

        if not alerts:

            result["status"] = "NO_ALERTS"

            result["message"] = (
                "No trend-based warnings detected."
            )

        return result


if __name__ == "__main__":

    engine = PlantHealthAlerts()

    result = engine.generate()

    print("\n===== LEAFY HEALTH ALERTS =====\n")

    print(json.dumps(result, indent=4))

    print("\nHEALTH ALERT ANALYSIS COMPLETED")
