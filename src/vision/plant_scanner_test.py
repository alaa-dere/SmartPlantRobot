import cv2
import json

from plant_health_scanner import PlantHealthScanner


frame = cv2.imread(
    "leafy_camera_test.jpg"
)

if frame is None:

    raise RuntimeError(
        "Cannot load plant image"
    )

scanner = PlantHealthScanner()

print("Plant Health Scanner initialized")

result = scanner.scan(frame)

print("\n===== SCANNER RESULT =====\n")

print(
    json.dumps(
        result,
        indent=4
    )
)

print("\n===== HISTORY =====")

records = scanner.get_history()

print("Saved reports:", len(records))

print("\nSCANNER TEST COMPLETED")
