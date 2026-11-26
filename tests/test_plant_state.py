import json

from src.ai.plant_state import PlantStateEngine

engine = PlantStateEngine()

tests = {
    "T01_NORMAL": {
        "soil_state": "NORMAL",
        "temperature_state": "NORMAL",
        "light_state": "SUFFICIENT",
        "humidity_state": "NORMAL",
        "water_tank_state": "AVAILABLE"
    },

    "T02_THIRSTY": {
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

    "T07_UNKNOWN_TANK": {
        "soil_state": "DRY"
    }
}

for name, data in tests.items():

    print("\n" + "=" * 55)
    print(name)
    print("=" * 55)

    result = engine.analyze(data)

    print(json.dumps(result, indent=2))
