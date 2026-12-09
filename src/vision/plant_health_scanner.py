import cv2
import json
import threading
import statistics

from datetime import datetime
from pathlib import Path
from plant_health_report import PlantHealthReport
from plant_health_history import PlantHealthHistory


class PlantHealthScanner:

    def __init__(self):

        self.report_engine = PlantHealthReport()
        self.history = PlantHealthHistory()

        self.lock = threading.Lock()

        self.output_dir = (
            Path(__file__).parent
            / "health_data"
            / "scans"
        )

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    # ==========================================
    # SINGLE FRAME SCAN
    # ==========================================

    def scan(self, frame):

        if frame is None or frame.size == 0:

            return {
                "status": "FAILED",
                "message": "No camera frame available"
            }

        with self.lock:

            frame = frame.copy()

            report = self.report_engine.generate(frame)

            if report["status"] != "SUCCESS":
                return report

            report["scan_method"] = "SINGLE_FRAME"
            report["frames_analyzed"] = 1

            return self.save_result(report, frame)

    # ==========================================
    # MULTIPLE FRAME ANALYSIS
    # ==========================================

    def scan_multiple(self, frames):

        if frames is None or len(frames) < 3:

            return {
                "status": "FAILED",
                "message": "At least 3 frames are required"
            }

        with self.lock:

            valid_frames = []
            reports = []

            print(
                "[HEALTH] Multiple frame analysis",
                flush=True
            )

            for index, frame in enumerate(frames):

                if frame is None or frame.size == 0:
                    continue

                frame = frame.copy()

                report = self.report_engine.generate(
                    frame
                )

                if report.get("status") != "SUCCESS":
                    continue

                reports.append(report)
                valid_frames.append(frame)

                print(
                    "[HEALTH] Frame", index + 1,
                    "| Green:",
                    report["color_analysis"]["green"],
                    "| Yellow:",
                    report["color_analysis"]["yellow"],
                    flush=True
                )

            if len(reports) < 3:

                return {
                    "status": "FAILED",
                    "message": "Not enough valid frames"
                }

            color_keys = [
                "green",
                "yellow",
                "brown",
                "dark",
                "unclassified"
            ]

            medians = {}

            for key in color_keys:

                values = [
                    r["color_analysis"][key]
                    for r in reports
                ]

                medians[key] = statistics.median(
                    values
                )

            # Select the real frame closest to
            # the median color measurements.

            best_index = min(
                range(len(reports)),
                key=lambda i: sum(
                    abs(
                        reports[i]["color_analysis"][key]
                        - medians[key]
                    )
                    for key in color_keys
                )
            )

            final_report = reports[best_index]

            final_frame = valid_frames[best_index]

            yellow_values = [
                r["color_analysis"]["yellow"]
                for r in reports
            ]

            green_values = [
                r["color_analysis"]["green"]
                for r in reports
            ]

            brown_values = [
                r["color_analysis"]["brown"]
                for r in reports
            ]

            spot_values = [
                r["spot_analysis"]["possible_spots"]
                for r in reports
            ]

            final_report["timestamp"] = (
                datetime.now().isoformat()
            )

            final_report["scan_method"] = (
                "MULTI_FRAME_MEDIAN_SELECTION"
            )

            final_report["frames_received"] = len(frames)

            final_report["frames_analyzed"] = len(reports)

            final_report["representative_frame"] = (
                best_index + 1
            )

            final_report["median_analysis"] = {

                key: round(value, 2)

                for key, value in medians.items()
            }

            final_report["measurement_stability"] = {

                "green_min": min(green_values),

                "green_max": max(green_values),

                "green_range": round(
                    max(green_values)
                    - min(green_values), 2
                ),

                "yellow_min": min(yellow_values),

                "yellow_max": max(yellow_values),

                "yellow_range": round(
                    max(yellow_values)
                    - min(yellow_values), 2
                ),

                "brown_min": min(brown_values),

                "brown_max": max(brown_values),

                "brown_range": round(
                    max(brown_values)
                    - min(brown_values), 2
                ),

                "median_possible_spots":
                    statistics.median(spot_values)
            }

            print(
                "[HEALTH] Valid frames:",
                len(reports),
                flush=True
            )

            print(
                "[HEALTH] Median yellow:",
                round(medians["yellow"], 2),
                "%",
                flush=True
            )

            print(
                "[HEALTH] Representative frame:",
                best_index + 1,
                flush=True
            )

            return self.save_result(
                final_report,
                final_frame
            )

    # ==========================================
    # SAVE REPORT AND IMAGE
    # ==========================================

    def save_result(self, report, frame):

        timestamp = report["timestamp"]

        filename = timestamp.replace(
            ":", "-"
        ).replace(".", "-")

        image_path = (
            self.output_dir
            / f"scan_{filename}.jpg"
        )

        if not cv2.imwrite(str(image_path), frame):

            return {
                "status": "FAILED",
                "message": "Cannot save scan image"
            }

        report["image_path"] = str(image_path)

        record_id = self.history.save_report(report)

        if record_id is None:

            return {
                "status": "FAILED",
                "message": "Cannot save health report"
            }

        changes = self.history.compare_latest()

        report_path = (
            self.output_dir
            / f"report_{filename}.json"
        )

        with open(
            report_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                report,
                file,
                indent=4
            )

        return {
            "status": "SUCCESS",
            "record_id": record_id,
            "report": report,
            "changes": changes
        }

    # ==========================================
    # HISTORY
    # ==========================================

    def get_latest(self):

        return self.history.get_latest_report()

    def get_history(self, limit=30):

        return self.history.get_history(
            limit=limit
        )
