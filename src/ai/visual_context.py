import json
import sqlite3

from pathlib import Path
from datetime import datetime
from src.ai.data_freshness import DataFreshness

from src.vision.plant_health_trends import PlantHealthTrends
from src.vision.plant_health_alerts import PlantHealthAlerts


class VisualContext:

    def __init__(self):

        self.health_trends = PlantHealthTrends()
        self.health_alerts = PlantHealthAlerts()

        self.db_path = (
            Path(__file__).resolve().parents[1]
            / "vision"
            / "health_data"
            / "plant_health.db"
        )

    def get_context(self):

        if not self.db_path.exists():

            return {
                "available": False,
                "reason": "No visual health database"
            }

        try:

            with sqlite3.connect(
                self.db_path.as_uri() + "?mode=ro",
                uri=True
            ) as connection:

                rows = connection.execute("""
                    SELECT report_json
                    FROM health_history
                    WHERE plant_name = ?
                    ORDER BY timestamp DESC, id DESC
                    LIMIT 2
                """, ("Pothos",)).fetchall()

        except sqlite3.Error as error:

            return {
                "available": False,
                "reason": str(error)
            }

        if not rows:

            return {
                "available": False,
                "reason": "No saved health scans"
            }

        latest = json.loads(rows[0][0])

        colors = latest["color_analysis"]
        spots = latest["spot_analysis"]

        timestamp = datetime.fromisoformat(
            latest["timestamp"]
        )

        now = datetime.now(timestamp.tzinfo)

        elapsed_seconds = (
            now - timestamp
        ).total_seconds()

        if elapsed_seconds < 0:
            age_minutes = None
        else:
            age_minutes = round(
                elapsed_seconds / 60,
                2
            )

        context = {
            "available": True,
            "source": "SAVED_CAMERA_SCAN",
            "plant_species": "Pothos",

            "last_scan": latest["timestamp"],

            "scan_age_minutes": age_minutes,

            "is_live_observation": False,

            "assessment": latest["assessment"],

            "visible_foliage": {
                "green_percentage": colors["green"],
                "yellow_percentage": colors["yellow"],
                "brown_percentage": colors["brown"],
                "dark_percentage": colors["dark"],
                "unclassified_percentage":
                    colors["unclassified"]
            },

            "possible_spots": spots["possible_spots"],

            "spot_area_percentage":
                spots["spot_area_percentage"],

            "disease_confirmed": False,

            "soil_moisture_known": False,

            "observations":
                latest["observations"],

            "recommendations":
                latest["recommendations"],

            "limitations":
                latest["limitations"],

            "history": {
                "available": False
            }
        }

        if len(rows) > 1:

            previous = json.loads(rows[1][0])

            old_colors = previous["color_analysis"]

            context["history"] = {

                "available": True,

                "previous_scan":
                    previous["timestamp"],

                "green_change": round(
                    colors["green"]
                    - old_colors["green"], 2
                ),

                "yellow_change": round(
                    colors["yellow"]
                    - old_colors["yellow"], 2
                ),

                "brown_change": round(
                    colors["brown"]
                    - old_colors["brown"], 2
                ),

                "spot_count_change": (
                    spots["possible_spots"]
                    - previous["spot_analysis"]
                    ["possible_spots"]
                ),

                "change_unit": "percentage_points_for_colors",

                "note": (
                    "Differences may result from "
                    "lighting, camera angle or "
                    "different visible leaves."
                )
            }

        # HEALTH TRENDS

        try:

            trend_result = self.health_trends.analyze(days=7)

            context["health_trends"] = trend_result

        except Exception as error:

            trend_result = None

            context["health_trends"] = {
                "status": "ERROR",
                "overall_trend": None,
                "error": str(error)
            }

        # HEALTH ALERTS

        try:

            if trend_result is not None:

                context["health_alerts"] = (
                    self.health_alerts.generate(
                        trend_result=trend_result
                    )
                )

            else:

                context["health_alerts"] = {
                    "status": "UNAVAILABLE",
                    "alerts": []
                }

        except Exception as error:

            context["health_alerts"] = {
                "status": "ERROR",
                "error": str(error)
            }

        context["data_freshness"] = (
            DataFreshness().evaluate(
                context.get("scan_age_minutes")
            )
        )

        return context
