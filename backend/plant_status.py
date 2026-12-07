import math
import time
from . import config

LDR_KEYS = ("fl", "fr", "bl", "br")

def clamp(value, low=0.0, high=100.0):
    return max(low, min(high, value))

def soil_percent(raw):
    if raw is None:
        return None
    span = config.SOIL_RAW_DRY - config.SOIL_RAW_WET
    if span == 0:
        return None
    return round(clamp((config.SOIL_RAW_DRY - raw) / span * 100.0), 1)

def soil_raw_from_percent(percent):
    span = config.SOIL_RAW_DRY - config.SOIL_RAW_WET
    return config.SOIL_RAW_DRY - span * percent / 100.0

def light_percent(ldr):
    values = [ldr[k] for k in LDR_KEYS if ldr.get(k) is not None]
    if not values:
        return None
    raw = max(sum(values) / len(values), 1.0)
    dark, bright = config.LIGHT_RAW_DARK, config.LIGHT_RAW_BRIGHT
    fraction = math.log(dark / raw) / math.log(dark / bright)
    return round(clamp(fraction * 100.0), 1)

def light_raw_from_percent(percent):
    dark, bright = config.LIGHT_RAW_DARK, config.LIGHT_RAW_BRIGHT
    return dark * math.exp(-math.log(dark / bright) * percent / 100.0)

LABELS = {
    "soil": {"low": "جافة", "ok": "مناسبة", "high": "مبلولة كثير"},
    "light": {"low": "خافت", "ok": "مناسب", "high": "قوي كثير"},
    "temperature": {"low": "بارد", "ok": "مناسبة", "high": "حار"},
    "humidity": {"low": "جاف", "ok": "مناسبة", "high": "رطب كثير"},
}

def level_of(name, value):
    if value is None:
        return None
    low, high = config.PLANT[name]
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "ok"

def metric(name, value, unit):
    if value is None:
        return None
    level = level_of(name, value)
    low, high = config.PLANT[name]
    return {
        "value": round(value, 1),
        "unit": unit,
        "level": level,
        "label": LABELS[name][level],
        "ideal": [low, high],
    }

def _problems(soil, light, temp, hum):
    found = []
    if soil is not None:
        low, high = config.PLANT["soil"]
        if soil < low:
            sev = 3 if soil < low / 2 else 2
            found.append(("thirsty", sev, "أنا عطشانة", f"رطوبة التربة {soil:.0f}% وهي أقل من المناسب.", "اسقِ النبتة قليلاً."))
        elif soil > high:
            sev = 3 if soil > high + 20 else 2
            found.append(("flooded", sev, "التربة مبلولة كثير", f"رطوبة التربة {soil:.0f}% وهي أعلى من المناسب.", "أوقف السقاية."))
    if temp is not None:
        low, high = config.PLANT["temperature"]
        if temp > high:
            sev = 3 if temp > high + 6 else 2
            found.append(("hot", sev, "الجو حار عليّ", f"الحرارة {temp:.1f}° وهي أعلى من المناسب.", "انقلني لمكان أبرد."))
        elif temp < low:
            sev = 3 if temp < low - 6 else 2
            found.append(("cold", sev, "أشعر بالبرد", f"الحرارة {temp:.1f}° وهي أقل من المناسب.", "انقلني لمكان أدفأ."))
    if light is not None:
        low, high = config.PLANT["light"]
        if light < low:
            sev = 2 if light < low / 2 else 1
            found.append(("dark", sev, "أحتاج ضو أكثر", f"الإضاءة {light:.0f}% وهي أقل من المناسب.", "حرّكني لمكان أقرب للنافذة."))
        elif light > high:
            found.append(("bright", 1, "الضو قوي عليّ", f"الإضاءة {light:.0f}% وهي أعلى من المناسب.", "ابعدني عن الشمس المباشرة."))
    if hum is not None:
        low, high = config.PLANT["humidity"]
        if hum < low:
            found.append(("dry_air", 1, "الهواء جاف", f"رطوبة الهواء {hum:.0f}% وهي أقل من المناسب.", "رشّ الماء قرب الأوراق."))
        elif hum > high:
            found.append(("humid_air", 1, "الهواء رطب كثير", f"رطوبة الهواء {hum:.0f}% وهي أعلى من المناسب.", "افتح نافذة."))
    return found

PENALTY = {1: 10, 2: 22, 3: 38}
PRIORITY = ["thirsty", "flooded", "hot", "cold", "dark", "bright", "dry_air", "humid_air"]

def plant_mood(soil, light, temp, hum):
    problems = _problems(soil, light, temp, hum)
    if soil is None and light is None and temp is None and hum is None:
        return {"state": "unknown", "score": None, "headline": "ما في قراءات بعد", "detail": "بانتظار السينسورات.", "tips": []}
    score = max(0, 100 - sum(PENALTY[p[1]] for p in problems))
    if not problems:
        return {"state": "happy", "score": score, "headline": "أنا مرتاحة", "detail": "كل القراءات ضمن المجال المناسب.", "tips": []}
    problems.sort(key=lambda p: (-p[1], PRIORITY.index(p[0])))
    main = problems[0]
    return {"state": main[0], "score": score, "headline": main[2], "detail": main[3], "tips": [{"state": p[0], "text": p[4]} for p in problems]}

def build_status(reading, mode, connected, now=None):
    now = time.time() if now is None else now
    soil = light = temp = hum = None
    age = None
    if reading is not None:
        soil = soil_percent(reading.get("soil_raw"))
        light = light_percent(reading.get("ldr", {}))
        temp = reading.get("temperature")
        hum = reading.get("humidity")
        age = round(max(0.0, now - reading["ts"]), 1)
    mood = plant_mood(soil, light, temp, hum) if connected else {
        "state": "offline", "score": None, "headline": "ما في اتصال مع الروبوت", "detail": "تأكد من تشغيل البرنامج.", "tips": []
    }
    return {
        "connected": bool(connected),
        "mode": mode,
        "plant_name": config.PLANT["name"],
        "age_sec": age,
        "plant": mood,
        "metrics": {
            "soil": metric("soil", soil, "%"),
            "light": metric("light", light, "%"),
            "temperature": metric("temperature", temp, "°C"),
            "humidity": metric("humidity", hum, "%"),
        },
    }
