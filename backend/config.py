import os
from pathlib import Path

# ---- التشغيل ----
MODE = os.environ.get("LEAFY_MODE", "mock")          # mock | serial
HOST = os.environ.get("LEAFY_HOST", "0.0.0.0")
PORT = int(os.environ.get("LEAFY_PORT", "8000"))
# توكن بسيط للأوامر المؤثرة (water / light-seek / stop / settings). اتركه فاضي = بدون حماية (للتجربة فقط)
API_TOKEN = os.environ.get("LEAFY_TOKEN", "")
DB_PATH = os.environ.get("LEAFY_DB", str(Path(__file__).resolve().parent / "leafy.db"))

# ---- Serial ----
SERIAL_PORT = os.environ.get("LEAFY_SERIAL_PORT", "")   # فاضي = اكتشاف تلقائي /dev/ttyACM* /dev/ttyUSB*
SERIAL_BAUD = 115200
SERIAL_BOOT_WAIT = 2.0        # الأردوينو بيعمل reset عند فتح المنفذ
HEARTBEAT_EVERY_SEC = 2.0     # PING للأردوينو (الـ watchdog عنده 15 ثانية)
STALE_AFTER_SEC = 10.0        # بعدها connected=false
ACK_TIMEOUT_SEC = 5.0

# ---- التاريخ ----
HISTORY_EVERY_SEC = 5.0
HISTORY_KEEP_DAYS = 30

# ---- المعايرة (عدّلها بقيم حقيقية!) ----
# حساس التربة: raw بالهواء = DRY ، raw بكاس ماء = WET
SOIL_RAW_DRY = 900.0
SOIL_RAW_WET = 400.0
# LDR: (أعلى raw = أغمق) بافتراض voltage divider معيّن. إذا دائرتك معكوسة بدّل القيمتين.
LIGHT_RAW_DARK = 700.0
LIGHT_RAW_BRIGHT = 40.0
# بطارية 2S Li-ion (غيّرها حسب بطاريتك)
BATTERY_EMPTY_V = 6.0
BATTERY_FULL_V = 8.4

# ---- نبتة أم محمود (المجال المناسب) ----
PLANT = {
    "name": "أم محمود",
    "soil": (45, 80),
    "light": (40, 80),
    "temperature": (18, 28),
    "humidity": (40, 70),
}
WELLNESS_WEIGHTS = {"soil": 0.35, "light": 0.30, "temperature": 0.20, "humidity": 0.15}  # تقديرية
WELLNESS_TOL = {"soil": 40, "light": 40, "temperature": 10, "humidity": 30}

# ---- الأمان والقرارات التلقائية ----
WATER_COOLDOWN_AUTO_SEC = 1800
WATER_COOLDOWN_MANUAL_SEC = 30
WATER_SETTLE_SEC = 90          # بعدها نتأكد إذا تحسنت الرطوبة
WATER_MIN_IMPROVE = 2.0        # نقاط % مطلوبة
LIGHT_COOLDOWN_SEC = 1800
LIGHT_SEEK_MAX_SEC = 60
BATTERY_MIN_FOR_MOVE = 15      # %
AUTONOMY_EVERY_SEC = 5

# ---- حد الطلبات ----
RATE_LIMIT_PER_MIN = 30

# ---- Ollama ----
OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"
OLLAMA_MODEL = "leafy"
MAX_CHAT_HISTORY = 6

# أسماء الحقول القادمة من الأردوينو (موحّدة: أربع زوايا)
KEY_ALIASES = {
    "fl": ["ldr_fl", "ldr_front_left"],
    "fr": ["ldr_fr", "ldr_front_right"],
    "bl": ["ldr_bl", "ldr_back_left"],
    "br": ["ldr_br", "ldr_back_right"],
    "soil_raw": ["soil_raw", "soil"],
    "temperature": ["temperature", "temp"],
    "humidity": ["humidity", "hum"],
    "pressure": ["pressure"],
    "battery_v": ["battery_v"],
}