"""حسابات وأدوار: owner (رؤى وعلاء: قراءة + تحكم) / viewer (قراءة فقط). الفرض بالـ backend."""
import hashlib
import hmac
import re
import secrets
import time
from collections import defaultdict, deque
from functools import wraps

from flask import g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from . import config, db

SESSION_DAYS = 30
USERNAME_RE = re.compile(r"^[a-z0-9_]{3,20}$")
_fails = defaultdict(deque)   # ip -> أوقات محاولات الدخول الفاشلة


def _h(token):
    return hashlib.sha256(token.encode()).hexdigest()


def public(u):
    return None if not u else {"username": u["username"], "display_name": u["display_name"], "role": u["role"]}


def validate_new(username, display_name, password):
    if not USERNAME_RE.match(username or ""):
        return "bad_username"
    if not (display_name or "").strip() or len(display_name) > 30:
        return "bad_name"
    if len(password or "") < 6:
        return "weak_password"
    return None


def create_user(username, display_name, password, role="viewer"):
    username = (username or "").strip().lower()
    err = validate_new(username, (display_name or "").strip(), password)
    if err:
        return err
    if role not in ("owner", "viewer"):
        return "bad_role"
    if db.get_user(username):
        return "user_exists"
    db.add_user(username, display_name.strip(), role, generate_password_hash(password))
    return None


def login(ip, username, password):
    q = _fails[ip]
    now = time.time()
    while q and now - q[0] > 600:
        q.popleft()
    if len(q) >= 10:
        return "rate_limited"
    u = db.get_user((username or "").strip().lower())
    if not u or not check_password_hash(u["pw_hash"], password or ""):
        q.append(now)
        return None
    token = secrets.token_urlsafe(32)
    db.add_session(_h(token), u["username"], now + SESSION_DAYS * 86400)
    return token, public(u)


def change_password(username, old, new):
    u = db.get_user(username)
    if not u or not check_password_hash(u["pw_hash"], old or ""):
        return "wrong_password"
    if len(new or "") < 6:
        return "weak_password"
    db.set_password(username, generate_password_hash(new))
    return None


def _token():
    return request.headers.get("X-Leafy-Token") or request.args.get("token") or ""  # query للـ <img> الخاص بالكاميرا


def current_user():
    tok = _token()
    if not tok:
        return None
    if config.API_TOKEN and hmac.compare_digest(tok, config.API_TOKEN):   # مفتاح الطوارئ/الاختبار (اختياري)
        return {"username": "admin", "display_name": "Admin", "role": "owner"}
    uname = db.get_session(_h(tok))
    return public(db.get_user(uname)) if uname else None


def logout():
    tok = _token()
    if tok:
        db.delete_session(_h(tok))


def require(role="viewer"):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            u = current_user()
            if u is None:
                return jsonify({"ok": False, "detail": "unauthorized"}), 401
            if role == "owner" and u["role"] != "owner":
                return jsonify({"ok": False, "detail": "forbidden"}), 403
            g.user = u
            return fn(*a, **kw)
        return wrapper
    return deco