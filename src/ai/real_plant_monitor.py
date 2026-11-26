import statistics
import time

from src.ai.real_sensor_adapter import RealSensorAdapter
from src.ai.sensor_validator import SensorValidator
from src.ai.plant_state_classifier import PlantStateClassifier


class RealPlantMonitor:

    def __init__(self, port=None):

        self.adapter = RealSensorAdapter(
            port=port
        )

        self.validator = SensorValidator(
            max_age_seconds=15
        )

        self.classifier = PlantStateClassifier()

    def get_state(self, soil_inserted=False):

        samples = []

        latest_raw = None

        # Collect five fresh samples
        for _ in range(5):

            raw = self.adapter.read_fresh()

            if raw is None:
                continue

            latest_raw = raw

            validated = self.validator.validate(raw)

            if validated["sensor_status"].get(
                "soil_raw"
            ) == "VALID":

                samples.append(
                    validated["sensor_values"]["soil_raw"]
                )

            time.sleep(0.05)

        # No sensor data received
        if latest_raw is None:

            latest_raw = {}

        else:

            latest_raw = latest_raw.copy()

        # Median filtering
        if len(samples) == 5:

            latest_raw["soil_raw"] = (
                statistics.median(samples)
            )

        else:

            latest_raw["soil_raw"] = None

        # Validate final readings
        validated = self.validator.validate(
            latest_raw
        )

        # Classify plant conditions
        conditions = self.classifier.classify(
            validated,
            soil_inserted=soil_inserted
        )

        return {
            "source": "REAL",
            "sensor_values":
                validated["sensor_values"],

            "sensor_status":
                validated["sensor_status"],

            "overall_status":
                validated["overall_status"],

            "conditions": conditions,

            "soil_inserted": soil_inserted,

            "received_at":
                latest_raw.get("received_at")
        }

    def close(self):

        self.adapter.close()
