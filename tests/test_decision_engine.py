import json

from src.ai.plant_state import PlantStateEngine
from src.ai.decision_engine import DecisionEngine

plant_engine = PlantStateEngine()
decision_engine = DecisionEngine()

tests = {
    "T01_NORMAL": {
        "soil_state": "NORMAL",
        "temperature_state": "NORMAL",
        "light_state": "SUFFICIENT",
        "humidity_state": "NORMAL",
        "water_tank_state": "AVAILABLE"
    },

    "T02_DRY_SOIL": {
        "soil_state": "DRY",
        "water_tank_state": "AVAILABLE"
    },

    "T03_EMPTY_TANK": {
        "soil_state": "DRY",
        "water_tank_state": "EMPTY"
    },

    "T04_MULTIPLE_PROBLEMS": {
        "soil_state": "DRY",
        "temperature_state": "HIGH",
        "light_state": "INSUFFICIENT",
        "humidity_state": "LOW",
        "water_tank_state": "EMPTY"
    },

    "T05_MISSING_DATA": {},

    "T06_WET_SOIL": {
        "soil_state": "WET",
        "water_tank_state": "AVAILABLE"
    },

    "T07_NEEDS_LIGHT": {
        "soil_state": "NORMAL",
        "temperature_state": "NORMAL",
        "light_state": "INSUFFICIENT"
    },

    "T08_UNKNOWN_TEMPERATURE": {
        "light_state": "INSUFFICIENT"
    },

    "T09_UNKNOWN_TANK": {
        "soil_state": "DRY"
    }
}

expected_actions = {
    "T01_NORMAL": "CONTINUE_MONITORING",
    "T02_DRY_SOIL": "ASSESS_WATERING",
    "T03_EMPTY_TANK": "REQUEST_TANK_REFILL",
    "T04_MULTIPLE_PROBLEMS": "REQUEST_TANK_REFILL",
    "T05_MISSING_DATA": "REQUEST_SENSOR_DATA",
    "T06_WET_SOIL": "AVOID_WATERING",
    "T07_NEEDS_LIGHT": "ASSESS_LIGHT_SEARCH",
    "T08_UNKNOWN_TEMPERATURE": "REQUEST_SENSOR_DATA",
    "T09_UNKNOWN_TANK": "REQUEST_SENSOR_DATA"
}

passed = 0

for name, conditions in tests.items():

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    state = plant_engine.analyze(conditions)

    decision = decision_engine.evaluate(state)

    print(json.dumps(decision, indent=2))

    correct = (
        decision["primary_action"]
        == expected_actions[name]
        and decision["execution_authorized"] is False
    )

    if name == "T04_MULTIPLE_PROBLEMS":

        blocked = {
            item["action"]
            for item in decision["blocked_actions"]
        }

        correct = correct and {
            "ASSESS_WATERING",
            "ASSESS_LIGHT_SEARCH"
        }.issubset(blocked)

    if correct:
        passed += 1
        print("RESULT: PASSED")
    else:
        print("RESULT: FAILED")

    print("Expected:", expected_actions[name])

print("\n" + "=" * 55)
print("FINAL TEST SUMMARY")
print("=" * 55)

print(f"Passed: {passed}/{len(tests)}")
print(f"Accuracy: {passed / len(tests) * 100:.1f}%")
