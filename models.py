import sqlite3
from contextlib import closing

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, type TEXT, source_ip TEXT,
    time TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS thresholds (
    type TEXT PRIMARY KEY, event_limit INTEGER
);
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY, type TEXT, score INTEGER, severity TEXT,
    message TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY, alert_id INTEGER UNIQUE, severity TEXT,
    state TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY, incident_id INTEGER, state TEXT,
    changed_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def connect(path):
    """Return rows that can be read by column name."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db


def init_db(path):
    """Create tables and default thresholds without overwriting admin changes."""
    with closing(connect(path)) as db:
        db.executescript(SCHEMA)
        for event_type, limit in {"failed login": 5, "port scan": 3}.items():
            db.execute("INSERT OR IGNORE INTO thresholds VALUES (?, ?)", (event_type, limit))
        db.commit()


def query(path, sql, args=()):
    """Run a read-only query."""
    with closing(connect(path)) as db:
        return db.execute(sql, args).fetchall()


def execute(path, sql, args=()):
    """Run one write and return the new row id, if any."""
    with closing(connect(path)) as db:
        cursor = db.execute(sql, args)
        db.commit()
        return cursor.lastrowid
