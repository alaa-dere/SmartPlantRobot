import cv2
from plant_health_analyzer import PlantHealthAnalyzer

frame = cv2.imread("leafy_camera_test.jpg")

if frame is None:
    raise RuntimeError("Cannot load plant image")

analyzer = PlantHealthAnalyzer()

result = analyzer.detect_spots(frame)

print("\n===== LEAFY SPOT ANALYSIS =====")
print("Status:", result["status"])

if result["status"] == "SUCCESS":

    print("Spot count:", result["spot_count"])
    print("Spot area percentage:", result["spot_percentage"], "%")

    for i, spot in enumerate(result["spots"], start=1):
        print(
            f"Spot {i}: "
            f"x={spot['x']}, y={spot['y']}, "
            f"w={spot['width']}, h={spot['height']}, "
            f"area={spot['area']}"
        )

    cv2.imwrite(
        "leafy_spot_mask.jpg",
        result["spot_mask"]
    )

    cv2.imwrite(
        "leafy_spot_analysis.jpg",
        result["output"]
    )

    print("\nSaved: leafy_spot_mask.jpg")
    print("Saved: leafy_spot_analysis.jpg")
    print("SPOT ANALYSIS COMPLETED")

else:
    print("Not enough visible plant area")
