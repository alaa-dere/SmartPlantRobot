import json
from datetime import datetime, timezone, timedelta

from src.ai.sensor_validator import SensorValidator


validator = SensorValidator(
    max_age_seconds=15
)


def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


normal_data = {
    "soil_raw": 450,
    "temperature": 25.0,
    "humidity": 55.0,
    "pressure": 950.0,
    "ldr_front": 80,
    "ldr_back": 130,
    "ldr_left": 100,
    "ldr_right": 160,
    "bme_connected": True,
    "received_at": current_time()
}


tests = [
    {
        "name": "T01_NORMAL_DATA",
        "data": normal_data
    },

    {
        "name": "T02_INVALID_SOIL",
        "data": {
            **normal_data,
            "soil_raw": 2500
        }
    },

    {
        "name": "T03_BME_DISCONNECTED",
        "data": {
            **normal_data,
            "bme_connected": False
        }
    },

    {
        "name": "T04_INVALID_HUMIDITY",
        "data": {
            **normal_data,
            "humidity": 150
        }
    },

    {
        "name": "T05_STALE_DATA",
        "data": {
            **normal_data,
            "received_at": (
                datetime.now(timezone.utc)
                - timedelta(minutes=5)
            ).isoformat()
        }
    },

    {
        "name": "T06_NO_DATA",
        "data": {}
    },

    {
        "name": "T07_MISSING_TIMESTAMP",
        "data": {
            **normal_data,
            "received_at": None
        }
    }
]


for test in tests:

    print("\n" + "=" * 55)
    print(test["name"])
    print("=" * 55)

    result = validator.validate(
        test["data"]
    )

    print(
        json.dumps(
            result,
            indent=2
        )
    )
