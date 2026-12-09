import cv2
import numpy as np


class ImageQualityChecker:

    def __init__(self):

        self.min_brightness = 35
        self.max_brightness = 225

        self.min_sharpness = 30

        self.min_plant_coverage = 15
        self.max_plant_coverage = 95

    def check(self, frame, face_count=0):

        if frame is None or frame.size == 0:

            return {
                "valid": False,
                "reason": "NO_FRAME"
            }

        if face_count > 0:

            return {
                "valid": False,
                "reason": "PERSON_IN_FRAME"
            }

        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        brightness = float(
            np.mean(gray)
        )

        sharpness = float(
            cv2.Laplacian(
                gray,
                cv2.CV_64F
            ).var()
        )

        hsv = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2HSV
        )

        green_mask = cv2.inRange(
            hsv,
            np.array([30, 30, 35]),
            np.array([95, 255, 255])
        )

        yellow_mask = cv2.inRange(
            hsv,
            np.array([15, 45, 60]),
            np.array([29, 255, 255])
        )

        plant_mask = cv2.bitwise_or(
            green_mask,
            yellow_mask
        )

        plant_coverage = (
            cv2.countNonZero(plant_mask)
            / plant_mask.size
            * 100
        )

        result = {

            "valid": True,

            "reason": "ACCEPTED",

            "brightness": round(
                brightness, 2
            ),

            "sharpness": round(
                sharpness, 2
            ),

            "plant_coverage": round(
                plant_coverage, 2
            )
        }

        if brightness < self.min_brightness:

            result["valid"] = False
            result["reason"] = "IMAGE_TOO_DARK"

        elif brightness > self.max_brightness:

            result["valid"] = False
            result["reason"] = "IMAGE_TOO_BRIGHT"

        elif sharpness < self.min_sharpness:

            result["valid"] = False
            result["reason"] = "IMAGE_BLURRY"

        elif plant_coverage < self.min_plant_coverage:

            result["valid"] = False
            result["reason"] = "INSUFFICIENT_PLANT_AREA"

        elif plant_coverage > self.max_plant_coverage:

            result["valid"] = False
            result["reason"] = "EXCESSIVE_COLOR_COVERAGE"

        return result
