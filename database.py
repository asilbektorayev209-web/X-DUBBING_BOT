import sqlite3
import os
from datetime import datetime

DB_PATH = os.getenv("DB_PATH", "xdubbing.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            added_at TEXT
        );

        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            joined_at TEXT
        );

        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            months INTEGER,
            approved_by INTEGER,
            approved_at TEXT,
            expires_at TEXT,
            status TEXT DEFAULT 'active'
        );

        CREATE TABLE IF NOT EXISTS pending_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            full_name TEXT,
            photo_file_id TEXT,
            submitted_at TEXT,
            status TEXT DEFAULT 'pending',
            admin_msg_ids TEXT DEFAULT '',
            rejected_reason TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS rejected_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            admin_id INTEGER,
            reason TEXT,
            rejected_at TEXT
        );

        CREATE TABLE IF NOT EXISTS channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            chat_id TEXT,
            type TEXT DEFAULT 'channel',
            added_at TEXT
        );

        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
    """)
    conn.commit()
    conn.close()

# ─── ADMINS ─────────────────────────────────────────────
def is_admin(user_id: int) -> bool:
    from config import OWNER_ID
    if user_id == OWNER_ID:
        return True
    conn = get_conn()
    row = conn.execute("SELECT 1 FROM admins WHERE user_id=?", (user_id,)).fetchone()
    conn.close()
    return row is not None

def add_admin(user_id: int, username: str, full_name: str):
    conn = get_conn()
    conn.execute(
        "INSERT OR IGNORE INTO admins (user_id, username, full_name, added_at) VALUES (?,?,?,?)",
        (user_id, username, full_name, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

def remove_admin(user_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM admins WHERE user_id=?", (user_id,))
    conn.commit()
    conn.close()

def get_admins():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM admins").fetchall()
    conn.close()
    return rows

# ─── USERS ──────────────────────────────────────────────
def save_user(user_id: int, username: str, full_name: str):
    conn = get_conn()
    conn.execute(
        "INSERT OR IGNORE INTO users (user_id, username, full_name, joined_at) VALUES (?,?,?,?)",
        (user_id, username or "", full_name, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

def get_all_users():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM users").fetchall()
    conn.close()
    return rows

def get_user_count():
    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    conn.close()
    return count

# ─── SUBSCRIPTIONS ──────────────────────────────────────
def add_subscription(user_id: int, months: int, approved_by: int):
    from datetime import timedelta
    now = datetime.now()
    expires = now + timedelta(days=30 * months)
    conn = get_conn()
    conn.execute(
        "INSERT INTO subscriptions (user_id, months, approved_by, approved_at, expires_at) VALUES (?,?,?,?,?)",
        (user_id, months, approved_by, now.isoformat(), expires.isoformat())
    )
    conn.commit()
    conn.close()
    return expires

def get_active_subscription(user_id: int):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM subscriptions WHERE user_id=? AND status='active' ORDER BY expires_at DESC LIMIT 1",
        (user_id,)
    ).fetchone()
    conn.close()
    return row

def get_active_subscriptions():
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM subscriptions WHERE status='active'"
    ).fetchall()
    conn.close()
    return rows

def expire_subscription(sub_id: int):
    conn = get_conn()
    conn.execute("UPDATE subscriptions SET status='expired' WHERE id=?", (sub_id,))
    conn.commit()
    conn.close()

# ─── PAYMENTS ───────────────────────────────────────────
def create_payment(user_id: int, username: str, full_name: str, photo_file_id: str) -> int:
    conn = get_conn()
    c = conn.cursor()
    c.execute(
        "INSERT INTO pending_payments (user_id, username, full_name, photo_file_id, submitted_at) VALUES (?,?,?,?,?)",
        (user_id, username or "", full_name, photo_file_id, datetime.now().isoformat())
    )
    conn.commit()
    pid = c.lastrowid
    conn.close()
    return pid

def get_payment(payment_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM pending_payments WHERE id=?", (payment_id,)).fetchone()
    conn.close()
    return row

def update_payment_status(payment_id: int, status: str, reason: str = ""):
    conn = get_conn()
    conn.execute(
        "UPDATE pending_payments SET status=?, rejected_reason=? WHERE id=?",
        (status, reason, payment_id)
    )
    conn.commit()
    conn.close()

def save_admin_msg_ids(payment_id: int, msg_ids: str):
    conn = get_conn()
    conn.execute("UPDATE pending_payments SET admin_msg_ids=? WHERE id=?", (msg_ids, payment_id))
    conn.commit()
    conn.close()

def log_rejection(user_id: int, admin_id: int, reason: str):
    conn = get_conn()
    conn.execute(
        "INSERT INTO rejected_log (user_id, admin_id, reason, rejected_at) VALUES (?,?,?,?)",
        (user_id, admin_id, reason, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

# ─── CHANNELS ───────────────────────────────────────────
def add_channel(name: str, chat_id: str, ch_type: str = "channel"):
    conn = get_conn()
    conn.execute(
        "INSERT INTO channels (name, chat_id, type, added_at) VALUES (?,?,?,?)",
        (name, chat_id, ch_type, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

def get_channels():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM channels").fetchall()
    conn.close()
    return rows

def get_channel(ch_id: int):
    conn = get_conn()
    row = conn.execute("SELECT * FROM channels WHERE id=?", (ch_id,)).fetchone()
    conn.close()
    return row

# ─── SETTINGS ───────────────────────────────────────────
def get_setting(key: str, default: str = "") -> str:
    conn = get_conn()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default

def set_setting(key: str, value: str):
    conn = get_conn()
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?,?)", (key, value))
    conn.commit()
    conn.close()
