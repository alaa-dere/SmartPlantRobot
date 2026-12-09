import sqlite3
import json
from pathlib import Path


class PlantHealthHistory:

    def __init__(self):

        self.data_dir = (
            Path(__file__).parent / "health_data"
        )

        self.data_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.db_path = (
            self.data_dir / "plant_health.db"
        )

        self.initialize_database()

    def initialize_database(self):

        with sqlite3.connect(self.db_path) as conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS health_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    plant_name TEXT NOT NULL,
                    assessment TEXT,
                    plant_coverage REAL,
                    green REAL,
                    yellow REAL,
                    brown REAL,
                    dark REAL,
                    unclassified REAL,
                    spot_count INTEGER,
                    spot_area REAL,
                    report_json TEXT,
                    UNIQUE(plant_name, timestamp)
                )
            """)

    def save_report(self, report):

        if report["status"] != "SUCCESS":
            return None

        colors = report["color_analysis"]

        spots = report["spot_analysis"]

        with sqlite3.connect(self.db_path) as conn:

            cursor = conn.execute("""
                INSERT OR IGNORE INTO health_history (
                    timestamp,
                    plant_name,
                    assessment,
                    plant_coverage,
                    green,
                    yellow,
                    brown,
                    dark,
                    unclassified,
                    spot_count,
                    spot_area,
                    report_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                report["timestamp"],
                report["plant_name"],
                report["assessment"],
                report["plant_coverage"],
                colors["green"],
                colors["yellow"],
                colors["brown"],
                colors["dark"],
                colors["unclassified"],
                spots["possible_spots"],
                spots["spot_area_percentage"],
                json.dumps(report)
            ))

            if cursor.rowcount == 0:
                return None

            return cursor.lastrowid

    def get_history(
        self,
        plant_name="Pothos",
        limit=30
    ):

        with sqlite3.connect(self.db_path) as conn:

            conn.row_factory = sqlite3.Row

            rows = conn.execute("""
                SELECT *
                FROM health_history
                WHERE plant_name = ?
                ORDER BY timestamp DESC, id DESC
                LIMIT ?
            """, (plant_name, limit)).fetchall()

        return [dict(row) for row in rows]

    def get_latest_report(
        self,
        plant_name="Pothos"
    ):

        history = self.get_history(
            plant_name, limit=1
        )

        if not history:
            return None

        return json.loads(
            history[0]["report_json"]
        )

    def compare_latest(
        self,
        plant_name="Pothos"
    ):

        history = self.get_history(
            plant_name, limit=2
        )

        if len(history) < 2:

            return {
                "status": "INSUFFICIENT_HISTORY"
            }

        latest = history[0]
        previous = history[1]

        changes = {}

        for key in [
            "green",
            "yellow",
            "brown",
            "dark",
            "spot_count",
            "spot_area"
        ]:

            changes[key] = round(
                latest[key] - previous[key],
                3
            )

        return {
            "status": "SUCCESS",
            "latest_timestamp": latest["timestamp"],
            "previous_timestamp": previous["timestamp"],
            "changes": changes,
            "note": (
                "Changes may be affected by lighting, "
                "camera angle and visible leaves."
            )
        }
