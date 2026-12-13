import sqlite3
from contextlib import contextmanager

from app.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    id    INTEGER PRIMARY KEY,
    name  TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS orders (
    id                 INTEGER PRIMARY KEY,
    customer_id        INTEGER NOT NULL REFERENCES customers(id),
    item_name          TEXT NOT NULL,
    amount             INTEGER NOT NULL,
    status             TEXT NOT NULL CHECK (status IN
        ('processing', 'shipped', 'out_for_delivery', 'delivered', 'cancelled')),
    shipping_method    TEXT NOT NULL,
    order_date         TEXT NOT NULL,
    estimated_delivery TEXT NOT NULL,
    delivered_date     TEXT,
    refund_status      TEXT NOT NULL DEFAULT 'none' CHECK (refund_status IN
        ('none', 'requested', 'approved'))
);

CREATE TABLE IF NOT EXISTS tickets (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_email TEXT,
    order_id       INTEGER,
    summary        TEXT NOT NULL,
    priority       TEXT NOT NULL DEFAULT 'normal',
    status         TEXT NOT NULL DEFAULT 'open',
    created_at     TEXT NOT NULL
);
"""


@contextmanager
def get_connection():
    """Open a connection; commit on success, roll back on error, always close."""
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(SCHEMA)