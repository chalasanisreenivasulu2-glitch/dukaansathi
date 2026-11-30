
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "dukaansaathi.db"


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER NOT NULL REFERENCES customers(id),
            kind TEXT NOT NULL CHECK(kind IN ('credit_sale','repayment')),
            amount_paise INTEGER NOT NULL CHECK(amount_paise > 0),
            payment_method TEXT,
            idempotency_key TEXT NOT NULL UNIQUE,
            note TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS pending_transactions (
            token TEXT PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES customers(id),
            kind TEXT NOT NULL CHECK(kind IN ('credit_sale','repayment')),
            amount_paise INTEGER NOT NULL CHECK(amount_paise > 0),
            payment_method TEXT,
            note TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """)

        # Safe migration for existing databases.
        columns = {
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(pending_transactions)"
            ).fetchall()
        }

        if "paid_now_paise" not in columns:
            db.execute("""
                ALTER TABLE pending_transactions
                ADD COLUMN paid_now_paise INTEGER NOT NULL DEFAULT 0
            """)
