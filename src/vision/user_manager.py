import sqlite3
import secrets
from pathlib import Path
from datetime import datetime


class UserManager:

    def __init__(self):

        self.data_dir = (
            Path(__file__).parent / "users"
        )

        self.data_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        self.db_path = (
            self.data_dir / "leafy_users.db"
        )

        self.initialize_database()

    def initialize_database(self):

        with sqlite3.connect(self.db_path) as conn:

            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    role TEXT DEFAULT 'visitor',
                    token TEXT UNIQUE NOT NULL,
                    created_at TEXT,
                    last_seen TEXT,
                    visit_count INTEGER DEFAULT 0
                )
            """)

    def register_user(self, name, role="visitor"):

        token = secrets.token_urlsafe(32)

        now = datetime.now().isoformat()

        with sqlite3.connect(self.db_path) as conn:

            cursor = conn.execute("""
                INSERT INTO users
                (name, role, token, created_at)
                VALUES (?, ?, ?, ?)
            """, (name, role, token, now))

            user_id = cursor.lastrowid

        return {
            "id": user_id,
            "name": name,
            "role": role,
            "token": token
        }

    def identify_user(self, token):

        with sqlite3.connect(self.db_path) as conn:

            conn.row_factory = sqlite3.Row

            user = conn.execute("""
                SELECT * FROM users
                WHERE token = ?
            """, (token,)).fetchone()

        if user is None:
            return None

        result = dict(user)
        result.pop("token", None)

        return result

    def record_visit(self, user_id):

        now = datetime.now().isoformat()

        with sqlite3.connect(self.db_path) as conn:

            conn.execute("""
                UPDATE users
                SET last_seen = ?,
                    visit_count = visit_count + 1
                WHERE id = ?
            """, (now, user_id))

    def get_all_users(self):

        with sqlite3.connect(self.db_path) as conn:

            conn.row_factory = sqlite3.Row

            users = conn.execute("""
                SELECT id, name, role,
                       created_at, last_seen,
                       visit_count
                FROM users
            """).fetchall()

        return [dict(user) for user in users]

    def delete_user(self, user_id):

        with sqlite3.connect(self.db_path) as conn:

            cursor = conn.execute("""
                DELETE FROM users
                WHERE id = ?
            """, (user_id,))

            return cursor.rowcount > 0
