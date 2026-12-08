import math
import time
from . import config

LDR_KEYS = ("fl", "fr", "bl", "br")  # أمامي-يسار، أمامي-يمين، خلفي-يسار، خلفي-يمين
DIRECTIONS = {
    "front": ("fl", "fr"),
    "back": ("bl", "br"),
    "left": ("fl", "bl"),
    "right": ("fr", "br"),
}


def clamp(v, lo=0.0, hi=100.0):
    return max(lo, min(hi, v))


def soil_percent(raw):
    if raw is None:
        return None
    span = config.SOIL_RAW_DRY - config.SOIL_RAW_WET
    if span == 0:
        return None
    return round(clamp((config.SOIL_RAW_DRY - raw) / span * 100.0), 1)


def soil_raw_from_percent(p):
    span = config.SOIL_RAW_DRY - config.SOIL_RAW_WET
    return config.SOIL_RAW_DRY - span * p / 100.0


def ldr_percent_one(raw):
    if raw is None:
        return None
    raw = max(raw, 1.0)
    dark, bright = config.LIGHT_RAW_DARK, config.LIGHT_RAW_BRIGHT
    frac = math.log(dark / raw) / math.log(dark / bright)
    return round(clamp(frac * 100.0), 1)


def light_raw_from_percent(p):
    dark, bright = config.LIGHT_RAW_DARK, config.LIGHT_RAW_BRIGHT
    return dark * math.exp(-math.log(dark / bright) * p / 100.0)


def ldr_percents(ldr):
    """قائمة بالترتيب [fl, fr, bl, br] (None إذا ما في قراءة)."""
    return [ldr_percent_one((ldr or {}).get(k)) for k in LDR_KEYS]


def light_percent(ldr):
    vals = [v for v in ldr_percents(ldr) if v is not None]
    return round(sum(vals) / len(vals), 1) if vals else None


def direction_percents(pcts):
    """Front=(fl+fr)/2 ، Back=(bl+br)/2 ، Left=(fl+bl)/2 ، Right=(fr+br)/2"""
    idx = {k: i for i, k in enumerate(LDR_KEYS)}
    out = {}
    for name, (a, b) in DIRECTIONS.items():
        pair = [pcts[idx[a]], pcts[idx[b]]]
        pair = [p for p in pair if p is not None]
        out[name] = round(sum(pair) / len(pair), 1) if pair else None
    return out


def strongest_direction(dirs):
    valid = {k: v for k, v in dirs.items() if v is not None}
    return max(valid, key=valid.get) if valid else None


def battery_info(volt):
    if volt is None:
        return None
    span = config.BATTERY_FULL_V - config.BATTERY_EMPTY_V
    pct = round(clamp((volt - config.BATTERY_EMPTY_V) / span * 100.0))
    return {"percent": pct, "voltage": round(volt, 2), "charging": None}  # charging غير معروف بدون حساس


def level_of(name, v):
    if v is None:
        return None
    lo, hi = config.PLANT[name]
    return "low" if v < lo else "high" if v > hi else "ok"


def metric(name, v, unit):
    if v is None:
        return None
    lo, hi = config.PLANT[name]
    return {"value": round(v, 1), "unit": unit, "level": level_of(name, v), "ideal": [lo, hi]}


def _band(v, lo, hi, tol):
    if v is None:
        return None
    return 100.0 if lo <= v <= hi else max(0.0, 100.0 - ((lo - v) if v < lo else (v - hi)) / tol * 100.0)


def wellness(soil, light, temp, hum):
    """Environmental Wellness Score (الأوزان تقديرية). الأجزاء الناقصة تُستبعد وتُعاد معايرة الأوزان."""
    vals = {"soil": soil, "light": light, "temperature": temp, "humidity": hum}
    parts, wsum, total = {}, 0.0, 0.0
    for k, v in vals.items():
        lo, hi = config.PLANT[k]
        p = _band(v, lo, hi, config.WELLNESS_TOL[k])
        parts[k] = None if p is None else round(p, 1)
        if p is not None:
            w = config.WELLNESS_WEIGHTS[k]
            wsum += w
            total += p * w
    score = round(total / wsum, 1) if wsum else None
    return {"score": score, "parts": parts}


def _problems(soil, light, temp, hum):
    out = []
    def chk(key, val, code_low, code_high, sev_fn):
        if val is None:
            return
        lo, hi = config.PLANT[key]
        if val < lo:
            out.append((code_low, sev_fn(val, lo, hi, False)))
        elif val > hi:
            out.append((code_high, sev_fn(val, lo, hi, True)))
    chk("soil", soil, "thirsty", "flooded", lambda v, lo, hi, up: (3 if v > hi + 20 else 2) if up else (3 if v < lo / 2 else 2))
    chk("temperature", temp, "cold", "hot", lambda v, lo, hi, up: (3 if v > hi + 6 else 2) if up else (3 if v < lo - 6 else 2))
    chk("light", light, "dark", "bright", lambda v, lo, hi, up: 1 if up else (2 if v < lo / 2 else 1))
    chk("humidity", hum, "dry_air", "humid_air", lambda v, lo, hi, up: 1)
    return out


PRIORITY = ["thirsty", "flooded", "hot", "cold", "dark", "bright", "dry_air", "humid_air"]


def plant_mood(soil, light, temp, hum, wscore):
    if all(v is None for v in (soil, light, temp, hum)):
        return {"state": "unknown", "score": None, "problems": []}
    probs = sorted(_problems(soil, light, temp, hum), key=lambda p: (-p[1], PRIORITY.index(p[0])))
    return {
        "state": probs[0][0] if probs else "happy",
        "score": wscore,
        "problems": [{"state": s, "severity": sev} for s, sev in probs],
    }


def build_status(reading, mode, connected, now=None):
    now = time.time() if now is None else now
    soil = light = temp = hum = None
    age = None
    pcts = [None] * 4
    r = reading or {}
    if reading is not None:
        soil = soil_percent(r.get("soil_raw"))
        pcts = ldr_percents(r.get("ldr", {}))
        light = light_percent(r.get("ldr", {}))
        temp, hum = r.get("temperature"), r.get("humidity")
        age = round(max(0.0, now - r["ts"]), 1)
    dirs = direction_percents(pcts)
    w = wellness(soil, light, temp, hum)
    mood = plant_mood(soil, light, temp, hum, w["score"]) if connected else {
        "state": "offline", "score": None, "problems": []}
    return {
        "connected": bool(connected),
        "mode": mode,
        "plant_name": config.PLANT["name"],
        "age_sec": age,
        "plant": mood,
        "wellness": w,
        "metrics": {
            "soil": metric("soil", soil, "%"),
            "light": metric("light", light, "%"),
            "temperature": metric("temperature", temp, "°C"),
            "humidity": metric("humidity", hum, "%"),
        },
        "ldr_percent": [0.0 if p is None else p for p in pcts],
        "ldr_available": [p is not None for p in pcts],
        "direction_percent": dirs,
        "strongest_direction": strongest_direction(dirs),
        "pressure": r.get("pressure"),
        "water_ok": r.get("water_ok"),             # True / False / None (غير متوفر)
        "battery": battery_info(r.get("battery_v")),
        "pump": {"running": bool(r.get("pump")) if r.get("pump") is not None else None},
        "distances": r.get("dist"),
        "cliff": r.get("cliff"),
    }