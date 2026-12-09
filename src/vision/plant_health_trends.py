import sqlite3
import json
import statistics

from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict


class PlantHealthTrends:

    MIN_DAYS = 3

    # Initial experimental thresholds
    COLOR_THRESHOLD = 2.0
    SPOT_AREA_THRESHOLD = 0.5

    def __init__(self):

        self.db_path = (
            Path(__file__).parent
            / "health_data"
            / "plant_health.db"
        )

    def load_records(self, days=7):

        if not self.db_path.exists():
            return []

        cutoff = (
            datetime.now()
            - timedelta(days=days)
        ).isoformat()

        uri = self.db_path.resolve().as_uri() + "?mode=ro"

        with sqlite3.connect(uri, uri=True) as conn:

            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT *
                FROM health_history
                WHERE plant_name = ?
                AND timestamp >= ?
                AND timestamp <= ?
                ORDER BY timestamp ASC
            """, (
                "Pothos",
                cutoff,
                datetime.now().isoformat()
            )).fetchall()

        return [dict(row) for row in rows]

    def daily_summary(self, records):

        grouped = defaultdict(list)

        for record in records:

            try:

                report = json.loads(
                    record["report_json"]
                )

                # Use only multiple-frame scans.
                # Avoid mixing old sample scans
                # and single-frame measurements.

                if report.get("scan_method") != (
                    "MULTI_FRAME_MEDIAN_SELECTION"
                ):
                    continue

                if report.get("frames_analyzed", 0) < 5:
                    continue

                day = datetime.fromisoformat(
                    record["timestamp"]
                ).date().isoformat()

                grouped[day].append(record)

            except (ValueError, TypeError, KeyError):
                continue

        summaries = []

        keys = [
            "green",
            "yellow",
            "brown",
            "dark",
            "spot_count",
            "spot_area"
        ]

        for day in sorted(grouped):

            scans = grouped[day]

            summary = {
                "date": day,
                "scan_count": len(scans)
            }

            for key in keys:

                values = [
                    scan[key]
                    for scan in scans
                    if scan[key] is not None
                ]

                summary[key] = (
                    round(statistics.median(values), 3)
                    if values
                    else None
                )

            summaries.append(summary)

        return summaries

    def metric_trend(self, values, threshold):

        change = values[-1] - values[0]

        differences = [
            values[i] - values[i - 1]
            for i in range(1, len(values))
        ]

        increasing = any(
            x >= threshold
            for x in differences
        )

        decreasing = any(
            x <= -threshold
            for x in differences
        )

        if increasing and decreasing:

            trend = "FLUCTUATING"

        elif change >= threshold:

            trend = "INCREASING"

        elif change <= -threshold:

            trend = "DECREASING"

        elif max(values) - min(values) >= threshold:

            trend = "FLUCTUATING"

        else:

            trend = "STABLE"

        return {
            "first": values[0],
            "latest": values[-1],
            "change": round(change, 3),
            "trend": trend
        }

    def analyze(self, days=7):

        records = self.load_records(days)

        daily = self.daily_summary(records)

        result = {
            "plant_name": "Pothos",
            "period_days": days,
            "total_records": len(records),
            "eligible_scans": sum(
                day["scan_count"]
                for day in daily
            ),
            "days_with_data": len(daily),
            "minimum_required_days": self.MIN_DAYS,
            "daily_history": daily,
            "status": "INSUFFICIENT_DATA",
            "overall_trend": "INSUFFICIENT_DATA",
            "metrics": {},
            "observations": [],
            "limitations": [
                "Visual trends only",
                "Lighting and camera angle may affect results",
                "Thresholds are experimental",
                "Disease diagnosis is not confirmed",
                "Soil moisture is not evaluated"
            ]
        }

        if len(daily) < self.MIN_DAYS:

            result["observations"].append(
                "At least three different days of "
                "multiple-frame scans are required."
            )

            return result

        thresholds = {
            "green": self.COLOR_THRESHOLD,
            "yellow": self.COLOR_THRESHOLD,
            "brown": self.COLOR_THRESHOLD,
            "dark": self.COLOR_THRESHOLD,
            "spot_area": self.SPOT_AREA_THRESHOLD
        }

        for key, threshold in thresholds.items():

            values = [
                day[key]
                for day in daily
            ]

            if any(value is None for value in values):
                continue

            result["metrics"][key] = (
                self.metric_trend(
                    values,
                    threshold
                )
            )

        metrics = result["metrics"]

        required = ["green", "yellow", "brown"]

        if not all(key in metrics for key in required):

            result["observations"].append(
                "Some color measurements are missing."
            )

            return result

        improving = 0
        declining = 0
        fluctuating = False

        for key, data in metrics.items():

            trend = data["trend"]

            if trend == "FLUCTUATING":

                fluctuating = True

            elif key == "green":

                if trend == "INCREASING":
                    improving += 1

                elif trend == "DECREASING":
                    declining += 1

            else:

                if trend == "INCREASING":
                    declining += 1

                elif trend == "DECREASING":
                    improving += 1

            if trend != "STABLE":

                result["observations"].append(
                    f"{key}: {trend.lower()} "
                    f"({data['change']:+.3f} "
                    "percentage points)"
                )

        if fluctuating or (improving and declining):

            overall = "FLUCTUATING"

        elif declining:

            overall = "DECLINING"

        elif improving:

            overall = "IMPROVING"

        else:

            overall = "STABLE"

        result["status"] = "SUCCESS"

        result["overall_trend"] = overall

        if not result["observations"]:

            result["observations"].append(
                "Visible foliage measurements "
                "remain relatively stable."
            )

        return result


if __name__ == "__main__":

    analyzer = PlantHealthTrends()

    result = analyzer.analyze(days=7)

    print("\n===== LEAFY HEALTH TRENDS =====\n")

    print(json.dumps(result, indent=4))

    print("\nHEALTH TREND ANALYSIS COMPLETED")
