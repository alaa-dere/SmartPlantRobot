from datetime import datetime, timezone
import math


class SensorValidator:

    SENSOR_RANGES = {
    "soil_raw": (0, 1023),

    "ldr_front_left": (0, 1023),
    "ldr_front_right": (0, 1023),
    "ldr_back_left": (0, 1023),
    "ldr_back_right": (0, 1023),

    "temperature": (-40, 85),
    "humidity": (0, 100),
    "pressure": (300, 1100)
    }

    ENVIRONMENT_SENSORS = {
        "temperature",
        "humidity",
        "pressure"
    }

    def __init__(self, max_age_seconds=15):

        self.max_age_seconds = max_age_seconds

    def validate_value(self, name, value):

        if value is None:
            return None, "MISSING"

        if isinstance(value, bool):
            return None, "INVALID_TYPE"

        if not isinstance(value, (int, float)):
            return None, "INVALID_TYPE"

        if not math.isfinite(value):
            return None, "INVALID_VALUE"

        minimum, maximum = self.SENSOR_RANGES[name]

        if not minimum <= value <= maximum:
            return None, "OUT_OF_RANGE"

        return value, "VALID"

    def check_freshness(self, timestamp):

        if not timestamp:
            return "UNKNOWN", None

        try:
            received_at = datetime.fromisoformat(
                timestamp.replace("Z", "+00:00")
            )

            if received_at.tzinfo is None:
                return "INVALID_TIMESTAMP", None

            now = datetime.now(timezone.utc)

            age = (
                now - received_at
            ).total_seconds()

            if age < 0:
                return "INVALID_TIMESTAMP", age

            if age > self.max_age_seconds:
                return "STALE", age

            return "FRESH", age

        except (ValueError, TypeError, AttributeError):
            return "INVALID_TIMESTAMP", None

    def validate(self, raw_data):

        if not isinstance(raw_data, dict):
            raw_data = {}

        freshness, age = self.check_freshness(
            raw_data.get("received_at")
        )

        bme_connected = raw_data.get(
            "bme_connected"
        )

        validated = {}
        status = {}

        for name in self.SENSOR_RANGES:

            if (
                name in self.ENVIRONMENT_SENSORS
                and bme_connected is False
            ):
                validated[name] = None
                status[name] = "DISCONNECTED"
                continue

            value, sensor_status = (
                self.validate_value(
                    name,
                    raw_data.get(name)
                )
            )

            if (
                sensor_status == "VALID"
                and freshness != "FRESH"
            ):
                value = None
                sensor_status = freshness

            validated[name] = value
            status[name] = sensor_status

        valid_count = sum(
            value == "VALID"
            for value in status.values()
        )

        if valid_count == len(status):
            overall_status = "VALID"

        elif valid_count > 0:
            overall_status = "PARTIAL"

        else:
            overall_status = "UNAVAILABLE"

        return {
            "validated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "freshness": freshness,

            "data_age_seconds": (
                round(age, 2)
                if age is not None
                else None
            ),

            "overall_status": overall_status,

            "sensor_values": validated,

            "sensor_status": status,

            "bme_connected": bme_connected,

            "valid_sensor_count": valid_count,

            "total_sensor_count": len(status)
        }
