import cv2
import json
import time

from pathlib import Path
from plant_health_scanner import PlantHealthScanner


class TestScanner(PlantHealthScanner):

    def save_result(self, report, frame):

        # Do not modify the real health history
        return {
            "status": "SUCCESS",
            "report": report,
            "test_only": True
        }


samples = Path(__file__).parent / "plant_samples"

frame1 = cv2.imread(
    str(samples / "sample_01.jpg")
)

frame2 = cv2.imread(
    str(samples / "sample_02.jpg")
)

if frame1 is None or frame2 is None:

    raise RuntimeError("Sample images not found")


# Create a brighter image to simulate
# temporary lighting variation

bright_frame = cv2.convertScaleAbs(
    frame1,
    alpha=1.3,
    beta=25
)


frames = [
    frame1.copy(),
    frame1.copy(),
    bright_frame,
    frame2.copy(),
    frame1.copy()
]


scanner = TestScanner()

print("\n===== MULTIPLE FRAME TEST =====\n")

start = time.perf_counter()

result = scanner.scan_multiple(frames)

elapsed = time.perf_counter() - start

print("\n===== FINAL RESULT =====\n")

print(
    json.dumps(
        result,
        indent=4
    )
)

print(
    "\nTotal processing time:",
    round(elapsed, 3),
    "seconds"
)

print("\nMULTIPLE FRAME TEST COMPLETED")
