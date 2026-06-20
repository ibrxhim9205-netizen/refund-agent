import sqlite3
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(__file__).parent / "data" / "crm.db"


def init_db():
    """Initialize the SQLite database schema."""
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            id          TEXT PRIMARY KEY,
            name        TEXT NOT NULL,
            email       TEXT UNIQUE NOT NULL,
            phone       TEXT,
            member_since DATE,
            tier        TEXT DEFAULT 'Bronze'
        );

        CREATE TABLE IF NOT EXISTS orders (
            id              TEXT PRIMARY KEY,
            customer_id     TEXT NOT NULL,
            product_name    TEXT NOT NULL,
            product_type    TEXT NOT NULL,
            amount          REAL NOT NULL,
            discount_percent INTEGER DEFAULT 0,
            is_final_sale   INTEGER DEFAULT 0,
            order_date      DATE NOT NULL,
            delivery_date   DATE,
            status          TEXT DEFAULT 'delivered',
            refund_status   TEXT DEFAULT 'none',
            refund_reason   TEXT,
            refund_amount   REAL,
            refund_date     DATE,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        );

        CREATE TABLE IF NOT EXISTS agent_sessions (
            session_id      TEXT PRIMARY KEY,
            created_at      DATETIME,
            customer_email  TEXT,
            decision        TEXT DEFAULT 'in_progress',
            total_tokens    INTEGER DEFAULT 0,
            latency_ms      INTEGER DEFAULT 0,
            last_message    TEXT,
            last_response   TEXT,
            trace           TEXT,
            messages        TEXT
        );
    """)

    conn.commit()
    conn.close()


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
