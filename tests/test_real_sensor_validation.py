import json
import time

from src.ai.real_sensor_adapter import RealSensorAdapter
from src.ai.sensor_validator import SensorValidator


adapter = RealSensorAdapter()

validator = SensorValidator(
    max_age_seconds=15
)

passed = 0
total = 5

try:

    for i in range(total):

        print(f"\n========== TEST {i + 1} ==========")

        raw_data = adapter.read_fresh()

        if raw_data is None:

            print("[FAIL] No sensor data")
            continue

        result = validator.validate(raw_data)

        print(json.dumps(result, indent=4))

        if (
            result["overall_status"] == "VALID"
            and result["freshness"] == "FRESH"
            and result["valid_sensor_count"] == 8
        ):

            passed += 1

            print("[PASS] All 8 sensors valid")

        else:

            print("[FAIL] Sensor validation failed")

        time.sleep(1)

except KeyboardInterrupt:

    print("\nTest stopped")

finally:

    adapter.close()

    print("\n==============================")
    print(f"FINAL RESULT: {passed}/{total}")
    print("==============================")
