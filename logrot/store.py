"""sqlite bookkeeping for rotation events."""

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS rotations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    archive TEXT NOT NULL,
    bytes INTEGER NOT NULL,
    rotated_at TEXT NOT NULL
)
"""


class RotationStore:
    """Thin wrapper around a sqlite file that holds rotation events."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.path)
        self._conn.execute(SCHEMA)
        self._conn.commit()

    def record(self, source, archive, size, rotated_at):
        self._conn.execute(
            'INSERT INTO rotations (source, archive, bytes, rotated_at) VALUES (?, ?, ?, ?)',
            (str(source), str(archive), int(size), rotated_at),
        )
        self._conn.commit()

    def recent(self, limit=20):
        cursor = self._conn.execute(
            'SELECT source, archive, bytes, rotated_at FROM rotations'
            ' ORDER BY id DESC LIMIT ?',
            (int(limit),),
        )
        return cursor.fetchall()

    def count(self):
        cursor = self._conn.execute('SELECT COUNT(*) FROM rotations')
        return int(cursor.fetchone()[0])

    def close(self):
        self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
