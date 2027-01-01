"""SQLite persistence helpers; no changes to the existing application's models."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

MIGRATION = Path(__file__).parent / 'migrations' / '001_screening.sql'

def connect(path: str):
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA busy_timeout=10000')
    return conn

def migrate(path: str):
    with connect(path) as conn:
        conn.executescript(MIGRATION.read_text(encoding='utf-8'))

@contextmanager
def transaction(path: str):
    conn = connect(path)
    try:
        conn.execute('BEGIN IMMEDIATE')
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
