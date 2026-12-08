import json
import sqlite3
import threading
import time

_conn = None
_lock = threading.Lock()

DEFAULT_SETTINGS = {
    "autoWater": True,
    "autoLight": True,
    "vacation": False,
    "water_below": 40,        # يسقي إذا الرطوبة أقل من هالقيمة
    "light_below": 35,        # يبحث عن ضوء إذا أقل من هالقيمة
    "quiet_start": 23,        # ساعات الهدوء (لا حركة تلقائية)
    "quiet_end": 6,
    "max_waters_per_day": 4,
}


def init(path):
    global _conn
    _conn = sqlite3.connect(path, check_same_thread=False)
    with _lock:
        _conn.executescript("""
        CREATE TABLE IF NOT EXISTS history(
            ts REAL PRIMARY KEY, soil REAL, light REAL, temperature REAL,
            humidity REAL, pressure REAL, wellness REAL);
        CREATE TABLE IF NOT EXISTS events(
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, key TEXT, source TEXT,
            why TEXT, result TEXT, ok INTEGER);
        CREATE INDEX IF NOT EXISTS ev_ts ON events(ts);
        CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
        CREATE TABLE IF NOT EXISTS users(
            username TEXT PRIMARY KEY, display_name TEXT, role TEXT, pw_hash TEXT, created REAL);
        CREATE TABLE IF NOT EXISTS sessions(
            token_hash TEXT PRIMARY KEY, username TEXT, expires REAL);
        """)
        try:
            _conn.execute("ALTER TABLE events ADD COLUMN actor TEXT")
        except sqlite3.OperationalError:
            pass  # العمود موجود
        _conn.commit()


def _exec(sql, args=()):
    with _lock:
        _conn.execute(sql, args)
        _conn.commit()


def _q(sql, args=()):
    with _lock:
        return _conn.execute(sql, args).fetchall()


def add_history(p):
    _exec("INSERT OR REPLACE INTO history VALUES(?,?,?,?,?,?,?)",
          (p["ts"], p.get("soil"), p.get("light"), p.get("temperature"),
           p.get("humidity"), p.get("pressure"), p.get("wellness")))


def history(since, max_points=600):
    rows = _q("SELECT ts,soil,light,temperature,humidity,pressure,wellness FROM history WHERE ts>=? ORDER BY ts", (since,))
    if len(rows) > max_points:
        step = len(rows) / max_points
        rows = [rows[int(i * step)] for i in range(max_points)]
    keys = ("t", "soil", "light", "temperature", "humidity", "pressure", "wellness")
    return [dict(zip(keys, r)) for r in rows]


def prune(days):
    _exec("DELETE FROM history WHERE ts<?", (time.time() - days * 86400,))


def add_event(key, source, why=None, result="", ok=True, ts=None, actor=None):
    _exec("INSERT INTO events(ts,key,source,why,result,ok,actor) VALUES(?,?,?,?,?,?,?)",
          (ts or time.time(), key, source, json.dumps(why or [], ensure_ascii=False), result, 1 if ok else 0, actor))


def events(limit=50):
    rows = _q("SELECT ts,key,source,why,result,ok,actor FROM events ORDER BY ts DESC LIMIT ?", (limit,))
    return [{"ts": r[0], "text_key": r[1], "source": r[2], "why": json.loads(r[3] or "[]"),
             "result": r[4], "ok": bool(r[5]), "actor": r[6]} for r in rows]


def count_events(keys, since, ok_only=True):
    ph = ",".join("?" * len(keys))
    sql = f"SELECT COUNT(*) FROM events WHERE key IN ({ph}) AND ts>=?" + (" AND ok=1" if ok_only else "")
    return _q(sql, (*keys, since))[0][0]


def last_event_ts(keys):
    ph = ",".join("?" * len(keys))
    r = _q(f"SELECT MAX(ts) FROM events WHERE key IN ({ph}) AND ok=1", tuple(keys))[0][0]
    return r or 0.0


def avg_wellness(since):
    r = _q("SELECT AVG(wellness) FROM history WHERE ts>=? AND wellness IS NOT NULL", (since,))[0][0]
    return None if r is None else round(r, 1)


def get_settings():
    rows = _q("SELECT v FROM kv WHERE k='settings'")
    saved = json.loads(rows[0][0]) if rows else {}
    return {**DEFAULT_SETTINGS, **saved}


def set_settings(s):
    _exec("INSERT OR REPLACE INTO kv VALUES('settings',?)", (json.dumps(s),))


# ---------- المستخدمون والجلسات ----------
def _user(r):
    return None if not r else {"username": r[0], "display_name": r[1], "role": r[2], "pw_hash": r[3]}


def add_user(username, display_name, role, pw_hash):
    _exec("INSERT INTO users VALUES(?,?,?,?,?)", (username, display_name, role, pw_hash, time.time()))


def get_user(username):
    rows = _q("SELECT username,display_name,role,pw_hash FROM users WHERE username=?", (username,))
    return _user(rows[0]) if rows else None


def list_users():
    return [_user(r) for r in _q("SELECT username,display_name,role,pw_hash FROM users ORDER BY role DESC, username")]


def delete_user(username):
    _exec("DELETE FROM sessions WHERE username=?", (username,))
    _exec("DELETE FROM users WHERE username=?", (username,))


def set_password(username, pw_hash):
    _exec("UPDATE users SET pw_hash=? WHERE username=?", (pw_hash, username))
    _exec("DELETE FROM sessions WHERE username=?", (username,))


def add_session(token_hash, username, expires):
    _exec("INSERT INTO sessions VALUES(?,?,?)", (token_hash, username, expires))
    _exec("DELETE FROM sessions WHERE expires<?", (time.time(),))


def get_session(token_hash):
    r = _q("SELECT username FROM sessions WHERE token_hash=? AND expires>?", (token_hash, time.time()))
    return r[0][0] if r else None


def delete_session(token_hash):
    _exec("DELETE FROM sessions WHERE token_hash=?", (token_hash,))