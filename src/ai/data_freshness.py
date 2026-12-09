import math


class DataFreshness:

    def evaluate(self, age_minutes):

        if (
            isinstance(age_minutes, bool)
            or not isinstance(age_minutes, (int, float))
            or not math.isfinite(age_minutes)
            or age_minutes < 0
        ):
            return {
                "status": "UNKNOWN",
                "age_minutes": None,
                "rescan_recommended": True,
                "message": (
                    "The age of my saved scan is unknown."
                )
            }

        if age_minutes < 60:
            status = "FRESH"
            rescan = False
            message = "My saved scan is less than an hour old."

        elif age_minutes < 1440:
            status = "RECENT"
            rescan = False
            message = (
                "My saved scan is less than 24 hours old."
            )

        elif age_minutes < 4320:
            status = "STALE"
            rescan = True
            message = (
                "My saved scan is more than or equal to one day old. "
                "A new scan is recommended."
            )

        else:
            status = "OUTDATED"
            rescan = True
            message = (
                "My saved scan is at least three days old. "
                "It may not reflect my current appearance. "
                "Please perform a new scan."
            )

        return {
            "status": status,
            "age_minutes": age_minutes,
            "rescan_recommended": rescan,
            "message": message
        }

    def warning(self, age_minutes):

        result = self.evaluate(age_minutes)

        if result["rescan_recommended"]:
            return result["message"]

        return ""
