import cv2
from plant_health_analyzer import PlantHealthAnalyzer


frame = cv2.imread("leafy_camera_test.jpg")

if frame is None:
    raise RuntimeError("Cannot load plant image")

analyzer = PlantHealthAnalyzer()

result = analyzer.analyze_colors(frame)

print("\n===== LEAFY COLOR ANALYSIS =====")

print("Status:", result["status"])

if result["status"] == "SUCCESS":

    print("Plant coverage:",
          result["plant_coverage"], "%")

    print("\nDetected leaf colors:")

    for color, percentage in result["colors"].items():

        print(
            f"{color.capitalize()}: "
            f"{percentage:.2f}%"
        )

    cv2.imwrite(
        "leafy_color_analysis.jpg",
        result["overlay"]
    )

    print("\nSaved: leafy_color_analysis.jpg")

    print("COLOR ANALYSIS COMPLETED")

else:
    print("Not enough visible plant area")
