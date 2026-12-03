"""SQLite connection, schema creation, and optional demo data."""
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@contextmanager
def db_transaction():
    db = get_db()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        default_reminder_days INTEGER NOT NULL DEFAULT 3,
        browser_notifications INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS subscriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        amount REAL NOT NULL CHECK(amount >= 0),
        currency TEXT NOT NULL DEFAULT 'INR',
        payment_method TEXT NOT NULL,
        billing_cycle TEXT NOT NULL,
        start_date TEXT NOT NULL,
        next_renewal_date TEXT NOT NULL,
        reminder_days INTEGER NOT NULL DEFAULT 3,
        status TEXT NOT NULL DEFAULT 'Active',
        description TEXT DEFAULT '',
        cancellation_url TEXT DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS payment_decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subscription_id INTEGER REFERENCES subscriptions(id) ON DELETE SET NULL,
        subscription_name TEXT NOT NULL,
        amount REAL NOT NULL,
        renewal_date TEXT NOT NULL,
        decision TEXT NOT NULL,
        payment_status TEXT NOT NULL DEFAULT 'Decision recorded; bank payment not verified',
        remind_at TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subscription_id INTEGER REFERENCES subscriptions(id) ON DELETE CASCADE,
        type TEXT NOT NULL,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        due_date TEXT,
        is_read INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS reminder_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subscription_id INTEGER NOT NULL REFERENCES subscriptions(id) ON DELETE CASCADE,
        reminder_date TEXT NOT NULL,
        days_before INTEGER NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(subscription_id, reminder_date, days_before)
    );
    CREATE TABLE IF NOT EXISTS trial_reminder_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        subscription_id INTEGER NOT NULL REFERENCES subscriptions(id) ON DELETE CASCADE,
        reminder_date TEXT NOT NULL,
        days_before INTEGER NOT NULL,
        UNIQUE(subscription_id, reminder_date, days_before)
    );
    CREATE INDEX IF NOT EXISTS idx_subscriptions_user ON subscriptions(user_id);
    CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, is_read);
    CREATE INDEX IF NOT EXISTS idx_decisions_user ON payment_decisions(user_id, created_at);
    """)
    # Safe, additive migration for databases created by earlier versions.
    columns = {row["name"] for row in db.execute("PRAGMA table_info(subscriptions)").fetchall()}
    if "is_free_trial" not in columns:
        db.execute("ALTER TABLE subscriptions ADD COLUMN is_free_trial INTEGER NOT NULL DEFAULT 0")
    if "trial_end_date" not in columns:
        db.execute("ALTER TABLE subscriptions ADD COLUMN trial_end_date TEXT")
    db.commit()


def seed_demo_data(user_id):
    """Add clearly labeled examples to a new account, not bank transactions."""
    db = get_db()
    exists = db.execute("SELECT 1 FROM subscriptions WHERE user_id=?", (user_id,)).fetchone()
    if exists:
        return
    today = date.today()
    examples = [
        ("Netflix (demo)", "Entertainment", 199, "UPI", "Monthly", 12, "Example subscription record"),
        ("Google One (demo)", "Technology", 130, "Credit Card", "Monthly", 18, "Example subscription record"),
        ("Microsoft 365 (demo)", "Productivity", 4899, "Debit Card", "Yearly", 45, "Example subscription record"),
    ]
    for name, category, amount, method, cycle, days, note in examples:
        renewal = today + timedelta(days=days)
        db.execute("""INSERT INTO subscriptions
          (user_id,name,category,amount,payment_method,billing_cycle,start_date,next_renewal_date,reminder_days,description)
          VALUES (?,?,?,?,?,?,?,?,3,?)""",
          (user_id,name,category,amount,method,cycle,today.isoformat(),renewal.isoformat(),note))
    db.commit()
