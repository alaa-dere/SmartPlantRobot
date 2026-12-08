import cv2
import json

from plant_health_report import PlantHealthReport


frame = cv2.imread("leafy_camera_test.jpg")

if frame is None:
    raise RuntimeError("Cannot load plant image")

engine = PlantHealthReport()

report = engine.generate(frame)

print("\n===== LEAFY HEALTH REPORT =====\n")

print(json.dumps(report, indent=4))

with open(
    "leafy_health_report.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        report,
        file,
        indent=4
    )

print("\nSaved: leafy_health_report.json")

print("HEALTH REPORT COMPLETED")
