import cv2
import numpy as np


class PlantHealthAnalyzer:

    def segment_plant(self, frame):

        # Reduce image noise
        blurred = cv2.GaussianBlur(
            frame, (5, 5), 0
        )

        # Convert BGR to HSV
        hsv = cv2.cvtColor(
            blurred, cv2.COLOR_BGR2HSV
        )

        # Green leaf color range
        lower_green = np.array([30, 30, 35])
        upper_green = np.array([95, 255, 255])

        # Yellow leaf color range
        lower_yellow = np.array([15, 45, 60])
        upper_yellow = np.array([29, 255, 255])

        green_mask = cv2.inRange(
            hsv, lower_green, upper_green
        )

        yellow_mask = cv2.inRange(
            hsv, lower_yellow, upper_yellow
        )

        # Combine green and yellow regions
        plant_mask = cv2.bitwise_or(
            green_mask, yellow_mask
        )

        kernel = np.ones(
            (5, 5), np.uint8
        )

        # Remove small background noise
        plant_mask = cv2.morphologyEx(
            plant_mask,
            cv2.MORPH_OPEN,
            kernel
        )

        # Fill small gaps
        plant_mask = cv2.morphologyEx(
            plant_mask,
            cv2.MORPH_CLOSE,
            kernel,
            iterations=2
        )

        # Find plant regions
        contours, _ = cv2.findContours(
            plant_mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        clean_mask = np.zeros_like(plant_mask)

        valid_regions = 0

        for contour in contours:

            area = cv2.contourArea(contour)

            if area >= 400:

                cv2.drawContours(
                    clean_mask,
                    [contour],
                    -1,
                    255,
                    cv2.FILLED
                )

                valid_regions += 1

        # Extract plant from background
        segmented = cv2.bitwise_and(
            frame,
            frame,
            mask=clean_mask
        )

        plant_pixels = cv2.countNonZero(
            clean_mask
        )

        total_pixels = (
            frame.shape[0] * frame.shape[1]
        )

        coverage = (
            plant_pixels / total_pixels * 100
        )

        return {
            "mask": clean_mask,
            "segmented": segmented,
            "plant_pixels": plant_pixels,
            "coverage": round(coverage, 2),
            "regions": valid_regions
        }

    def analyze_colors(self, frame):

        result = self.segment_plant(frame)

        kernel = np.ones((3, 3), np.uint8)

        plant_mask = cv2.erode(
            result["mask"], kernel, iterations=1
        )

        plant_pixels = cv2.countNonZero(
            plant_mask
        )

        if plant_pixels < 400:
            return {
                "status": "INSUFFICIENT_PLANT_AREA"
            }

        hsv = cv2.cvtColor(
            frame, cv2.COLOR_BGR2HSV
        )

        ranges = {
            "green": (
                [30, 30, 50],
                [95, 255, 255]
            ),
            "yellow": (
                [15, 45, 75],
                [29, 255, 255]
            ),
            "brown": (
                [0, 50, 50],
                [20, 255, 150]
            ),
            "dark": (
                [0, 0, 0],
                [179, 255, 49]
            )
        }

        colors = {
            "green": (0, 200, 0),
            "yellow": (0, 255, 255),
            "brown": (40, 80, 170),
            "dark": (160, 0, 160)
        }

        percentages = {}

        classified_mask = np.zeros_like(
            plant_mask
        )

        overlay = frame.copy()

        for name in [
            "dark", "brown", "yellow", "green"
        ]:

            lower, upper = ranges[name]

            mask = cv2.inRange(
                hsv,
                np.array(lower),
                np.array(upper)
            )

            mask = cv2.bitwise_and(
                mask, plant_mask
            )

            mask = cv2.bitwise_and(
                mask,
                cv2.bitwise_not(classified_mask)
            )

            pixels = cv2.countNonZero(mask)

            percentages[name] = round(
                pixels / plant_pixels * 100, 2
            )

            overlay[mask > 0] = colors[name]

            classified_mask = cv2.bitwise_or(
                classified_mask, mask
            )

        unknown_mask = cv2.bitwise_and(
            plant_mask,
            cv2.bitwise_not(classified_mask)
        )

        percentages["unclassified"] = round(
            cv2.countNonZero(unknown_mask)
            / plant_pixels * 100,
            2
        )

        overlay = cv2.addWeighted(
            frame, 0.6,
            overlay, 0.4,
            0
        )

        return {
            "status": "SUCCESS",
            "plant_coverage": result["coverage"],
            "colors": percentages,
            "overlay": overlay,
            "segmented": result["segmented"]
        }

    def detect_spots(self, frame):

        result = self.segment_plant(frame)

        plant_mask = result["mask"]

        plant_pixels = cv2.countNonZero(plant_mask)

        if plant_pixels < 400:
            return {
                "status": "INSUFFICIENT_PLANT_AREA"
            }

        hsv = cv2.cvtColor(
            frame, cv2.COLOR_BGR2HSV
        )

        # Dark spots
        dark_mask = cv2.inRange(
            hsv,
            np.array([0, 0, 0]),
            np.array([179, 255, 60])
        )

        # Brown-ish spots
        brown_mask = cv2.inRange(
            hsv,
            np.array([0, 40, 30]),
            np.array([25, 255, 170])
        )

        spot_mask = cv2.bitwise_or(
            dark_mask, brown_mask
        )

        spot_mask = cv2.bitwise_and(
            spot_mask, plant_mask
        )

        kernel = np.ones((3, 3), np.uint8)

        spot_mask = cv2.morphologyEx(
            spot_mask,
            cv2.MORPH_OPEN,
            kernel
        )

        spot_mask = cv2.morphologyEx(
            spot_mask,
            cv2.MORPH_CLOSE,
            kernel
        )

        contours, _ = cv2.findContours(
            spot_mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE
        )

        output = frame.copy()

        detected_spots = []
        total_spot_pixels = 0

        for contour in contours:

            area = cv2.contourArea(contour)

            if area < 6 or area > 1200:
                continue

            x, y, w, h = cv2.boundingRect(contour)

            total_spot_pixels += area

            detected_spots.append({
                "x": int(x),
                "y": int(y),
                "width": int(w),
                "height": int(h),
                "area": round(float(area), 2)
            })

            cv2.rectangle(
                output,
                (x, y),
                (x + w, y + h),
                (0, 0, 255),
                2
            )

            cv2.putText(
                output,
                f"Spot {len(detected_spots)}",
                (x, max(20, y - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (0, 0, 255),
                1
            )

        spot_percentage = round(
            total_spot_pixels / plant_pixels * 100,
            3
        )

        cv2.putText(
            output,
            f"Spots: {len(detected_spots)}",
            (10, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2
        )

        cv2.putText(
            output,
            f"Spot area: {spot_percentage}%",
            (10, 56),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255),
            2
        )

        return {
            "status": "SUCCESS",
            "spot_count": len(detected_spots),
            "spot_percentage": spot_percentage,
            "spots": detected_spots,
            "spot_mask": spot_mask,
            "output": output
        }

