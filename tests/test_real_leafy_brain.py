import json
import time

from src.ai.brain import LeafyBrain
from src.ai.real_plant_monitor import RealPlantMonitor


brain = LeafyBrain()

monitor = RealPlantMonitor()


print("\n================================")
print("      LEAFY REAL AI SYSTEM")
print("================================")
print("Mode: REAL SENSOR DATA")
print("Read-only mode")
print("Commands: /sensors, /soil, /exit")
print("================================\n")


def ask_soil_position():

    return (
        input(
            "Is the soil sensor inserted into soil? (y/n): "
        ).strip().lower() == "y"
    )


try:

    soil_inserted = ask_soil_position()

    while True:

        question = input("\nYou: ").strip()

        if not question:
            continue

        if question == "/exit":
            break

        if question == "/soil":

            soil_inserted = ask_soil_position()

            continue

        start = time.perf_counter()

        # Get new sensor data before each question
        state = monitor.get_state(
            soil_inserted=soil_inserted
        )

        if question == "/sensors":

            print(
                json.dumps(state, indent=4)
            )

            continue

        print("\n[DATA SOURCE]", state["source"])

        print(
            "[SENSOR STATUS]",
            state["overall_status"]
        )

        print(
            "[PLANT CONDITIONS]",
            state["conditions"]
        )

        result = brain.chat(
            question=question,
            conditions=state["conditions"],
            sensor_values=state["sensor_values"],
            source="REAL"
        )

        response = result["response"]

        print("\nLeafy:", response["answer"])

        print("\n[AI ROUTE]", response["route"])

        print(
            "[AI RESPONSE TIME]",
            response["response_seconds"],
            "seconds"
        )

        print(
            "[TOTAL TIME]",
            round(time.perf_counter() - start, 3),
            "seconds"
        )

except KeyboardInterrupt:

    print("\nLeafy stopped.")

finally:

    monitor.close()
