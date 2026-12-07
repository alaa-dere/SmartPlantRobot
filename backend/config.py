import os

MODE = os.environ.get("LEAFY_MODE", "mock")
HOST = os.environ.get("LEAFY_HOST", "0.0.0.0")
PORT = int(os.environ.get("LEAFY_PORT", "8000"))

SERIAL_PORT = os.environ.get("LEAFY_SERIAL_PORT", "")
SERIAL_BAUD = 115200
STALE_AFTER_SEC = 10.0

HISTORY_EVERY_SEC = 5.0
HISTORY_MAX_POINTS = 720

SOIL_RAW_DRY = 900.0
SOIL_RAW_WET = 400.0
LIGHT_RAW_DARK = 700.0
LIGHT_RAW_BRIGHT = 40.0

PLANT = {
    "name": "نبتتي",
    "soil": (40, 70),
    "light": (35, 90),
    "temperature": (18, 30),
    "humidity": (35, 75),
}

KEY_ALIASES = {
    "fl": ["ldr_front_left", "ldr_fl", "front"],
    "fr": ["ldr_front_right", "ldr_fr", "right"],
    "bl": ["ldr_back_left", "ldr_bl", "left"],
    "br": ["ldr_back_right", "ldr_br", "back"],
    "soil_raw": ["soil_raw", "soil", "soil_moisture"],
    "temperature": ["temperature", "temp", "temperature_c", "bme_temp"],
    "humidity": ["humidity", "hum", "bme_humidity"],
    "pressure": ["pressure", "pressure_hpa", "bme_pressure"],
}
