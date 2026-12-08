from plant_health_analyzer import PlantHealthAnalyzer
from datetime import datetime


class PlantHealthReport:

    def __init__(self):

        self.analyzer = PlantHealthAnalyzer()

    def generate(self, frame):

        color_result = self.analyzer.analyze_colors(frame)

        spot_result = self.analyzer.detect_spots(frame)

        if (
            color_result["status"] != "SUCCESS"
            or spot_result["status"] != "SUCCESS"
        ):

            return {
                "status": "FAILED",
                "message": "Not enough visible foliage"
            }

        colors = color_result["colors"]

        green = colors["green"]
        yellow = colors["yellow"]
        brown = colors["brown"]
        dark = colors["dark"]
        unknown = colors["unclassified"]

        spot_count = spot_result["spot_count"]

        spot_area = spot_result["spot_percentage"]

        observations = []
        recommendations = []

        # Visible foliage assessment

        if green >= 85:

            assessment = "PREDOMINANTLY_GREEN"

            observations.append(
                "Most analyzed foliage is green."
            )

        elif green >= 60:

            assessment = "MIXED_FOLIAGE_COLORS"

            observations.append(
                "Visible foliage contains mixed colors."
            )

        else:

            assessment = "VISUAL_REVIEW_REQUIRED"

            recommendations.append(
                "Inspect the visible foliage manually."
            )

        # Yellow color assessment

        if yellow >= 5:

            observations.append(
                "Noticeable yellow areas detected."
            )

            recommendations.append(
                "Compare yellow areas with natural "
                "Pothos variegation and previous images."
            )

        # Brown color assessment

        if brown >= 2:

            observations.append(
                "Brown-colored areas detected."
            )

            recommendations.append(
                "Inspect brown areas for visible damage."
            )

        # Dark spot assessment

        if spot_count > 0:

            observations.append(
                f"{spot_count} possible dark spots detected."
            )

            recommendations.append(
                "Inspect highlighted regions manually. "
                "Some may be shadows or leaf veins."
            )

        # Image quality assessment

        if unknown >= 15:

            recommendations.append(
                "Retake the image with more even lighting."
            )

        if not recommendations:

            recommendations.append(
                "Continue regular visual monitoring."
            )

        return {
            "status": "SUCCESS",
            "plant_name": "Pothos",
            "plant_species": "Pothos",

            "timestamp": datetime.now().isoformat(),

            "assessment": assessment,

            "plant_coverage":
                color_result["plant_coverage"],

            "color_analysis": {
                "green": green,
                "yellow": yellow,
                "brown": brown,
                "dark": dark,
                "unclassified": unknown
            },

            "spot_analysis": {
                "possible_spots": spot_count,
                "spot_area_percentage": spot_area,
                "spots_confirmed": False
            },

            "observations": observations,

            "recommendations": recommendations,

            "sensor_data_available": False,

            "assessment_scope": "VISIBLE_FOLIAGE_ONLY",

            "limitations": [
                "Color-based visual analysis",
                "Natural variegation may affect results",
                "Lighting and shadows may affect results",
                "Hidden leaves cannot be analyzed",
                "Disease diagnosis is not confirmed",
                "Soil moisture is unknown"
            ]
        }
