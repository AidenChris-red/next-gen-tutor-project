import sqlite3
from contextlib import closing
from pathlib import Path


class History:
    def __init__(self, path=None):
        self.path = path or Path.home() / ".nextgentutor" / "history.sqlite"

    def record(self, key, ok, *, consent=False):
        if not consent:
            raise PermissionError("consent required")
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if self.path.is_symlink():
            raise ValueError("unsafe history path")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS progress(id TEXT PRIMARY KEY, attempts INTEGER, hits INTEGER, streak INTEGER)"
            )
            db.execute(
                "INSERT INTO progress VALUES (?,1,?,?) ON CONFLICT(id) DO UPDATE SET attempts=attempts+1,hits=hits+?, streak=(streak+1)*?",
                (key, ok, ok, ok, ok),
            )

    def rows(self):
        if self.path.is_symlink():
            raise ValueError("unsafe history path")
        if not self.path.exists():
            return []
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(
                "SELECT * FROM progress ORDER BY streak, hits*1.0/attempts,id"
            ).fetchall()

    def delete(self):
        self.path.unlink(missing_ok=True)
