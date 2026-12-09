import cv2
import time
import json
import tempfile

from pathlib import Path

from automatic_health_monitor import AutomaticHealthMonitor
from plant_health_scanner import PlantHealthScanner


class TestScanner:

    def __init__(self, folder):

        self.engine = PlantHealthScanner()
        self.folder = Path(folder)
        self.count = 0

    def scan(self, frame):

        report = self.engine.report_engine.generate(
            frame
        )

        if report.get("status") != "SUCCESS":
            return report

        self.count += 1

        path = (
            self.folder
            / f"test_report_{self.count}.json"
        )

        path.write_text(
            json.dumps(report, indent=4),
            encoding="utf-8"
        )

        return {
            "status": "SUCCESS",
            "record_id": self.count,
            "report": report
        }


samples = Path(__file__).parent / "plant_samples"

frame1 = cv2.imread(
    str(samples / "sample_01.jpg")
)

frame2 = cv2.imread(
    str(samples / "sample_02.jpg")
)

if frame1 is None or frame2 is None:

    raise RuntimeError(
        "Plant sample images not found"
    )


with tempfile.TemporaryDirectory() as folder:

    monitor = AutomaticHealthMonitor(
        scanner=TestScanner(folder),
        interval_seconds=5
    )

    print("\n===== AUTOMATIC HEALTH TEST =====")

    for second in range(26):

        if second < 10:

            frame = frame1

        elif second < 20:

            frame = frame2

        else:

            frame = None

        result = monitor.update(
            frame,
            camera_connected=frame is not None,
            face_count=0
        )

        if result is not None:

            print("\nSCAN RESULT:")

            print(
                json.dumps(
                    result,
                    indent=4
                )
            )

        status = monitor.get_status()

        print(
            "Second:", second,
            "| Status:", status["status"],
            "| Next scan:",
            status["next_scan_seconds"]
        )

        time.sleep(1)

    print("\n===== FINAL MONITOR STATUS =====")

    print(
        json.dumps(
            monitor.get_status(),
            indent=4
        )
    )

print("\nAUTOMATIC HEALTH TEST COMPLETED")
