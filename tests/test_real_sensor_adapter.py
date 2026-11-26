import json
import time

from src.ai.real_sensor_adapter import RealSensorAdapter


adapter = RealSensorAdapter()

try:

    for i in range(5):

        print(f"\n========== TEST {i + 1} ==========")

        data = adapter.read_fresh()

        if data is None:

            print("[ERROR] No fresh sensor data")

        else:

            print(
                json.dumps(data, indent=4)
            )

        time.sleep(1)

except KeyboardInterrupt:

    print("\nTest stopped")

finally:

    adapter.close()
