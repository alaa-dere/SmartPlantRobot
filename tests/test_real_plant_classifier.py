import json
import time
import statistics

from src.ai.real_sensor_adapter import RealSensorAdapter
from src.ai.sensor_validator import SensorValidator
from src.ai.plant_state_classifier import PlantStateClassifier


adapter = RealSensorAdapter()
validator = SensorValidator()
classifier = PlantStateClassifier()

try:

    soil_inserted = (
        input(
            "Is the soil sensor inserted into soil? (y/n): "
        ).strip().lower() == "y"
    )

    for i in range(5):

        print(f"\n========== TEST {i + 1} ==========")

        samples = []
        latest = None

        for _ in range(5):

            raw = adapter.read_fresh()

            if raw is None:
                continue

            result = validator.validate(raw)
            latest = result

            if result["sensor_status"].get(
                "soil_raw"
            ) == "VALID":

                samples.append(
                    result["sensor_values"]["soil_raw"]
                )

        if latest is None:

            print("[ERROR] No sensor data")
            continue

        if len(samples) == 5:

            latest["sensor_values"]["soil_raw"] = (
                statistics.median(samples)
            )

            latest["sensor_status"]["soil_raw"] = (
                "VALID"
            )

        else:

            latest["sensor_values"]["soil_raw"] = None

            latest["sensor_status"]["soil_raw"] = (
                "INSUFFICIENT_SAMPLES"
            )

        conditions = classifier.classify(
            latest,
            soil_inserted=soil_inserted
        )

        print("\n[SENSOR VALUES]")

        print(
            json.dumps(
                latest["sensor_values"],
                indent=4
            )
        )

        print("\n[CLASSIFIED CONDITIONS]")

        print(
            json.dumps(
                conditions,
                indent=4
            )
        )

        time.sleep(1)

except KeyboardInterrupt:

    print("\nTest stopped")

finally:

    adapter.close()
