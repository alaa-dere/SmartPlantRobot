import cv2
from plant_health_analyzer import PlantHealthAnalyzer


image_path = "leafy_camera_test.jpg"

frame = cv2.imread(image_path)

if frame is None:
    raise RuntimeError("Cannot load plant image")

print("Plant image loaded successfully")

analyzer = PlantHealthAnalyzer()

result = analyzer.segment_plant(frame)

print("\n===== PLANT SEGMENTATION =====")

print("Resolution:",
      frame.shape[1], "x", frame.shape[0])

print("Plant pixels:", result["plant_pixels"])

print("Plant coverage:", result["coverage"], "%")

print("Detected regions:", result["regions"])

cv2.imwrite(
    "leafy_plant_mask.jpg",
    result["mask"]
)

cv2.imwrite(
    "leafy_plant_segmented.jpg",
    result["segmented"]
)

print("\nSaved: leafy_plant_mask.jpg")
print("Saved: leafy_plant_segmented.jpg")

print("SEGMENTATION TEST COMPLETED")
