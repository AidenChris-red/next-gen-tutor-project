"""Consent-gated counters and a conservative calendar-day review scheduler."""

import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

INTERVALS = (1, 3, 7, 14, 30)


def schedule(
    previous: tuple[int, str] | None, correct: bool, today: date
) -> tuple[int, str]:
    """A miss is due immediately. An early repeat never advances a future date."""
    if not correct:
        return 0, today.isoformat()
    stage, due = previous or (0, today.isoformat())
    if due > today.isoformat():
        return stage, due
    days = INTERVALS[min(stage, len(INTERVALS) - 1)]
    return min(stage + 1, len(INTERVALS)), (today + timedelta(days=days)).isoformat()


class History:
    def __init__(self, path=None):
        self.path = path or Path.home() / ".nextgentutor" / "history.sqlite"

    def _connect(self):
        if self.path.is_symlink():
            raise ValueError("unsafe history path")
        return closing(sqlite3.connect(self.path))

    def record(self, key, ok, *, consent=False, today=None):
        if not consent:
            raise PermissionError("consent required")
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self._connect() as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS progress(id TEXT PRIMARY KEY, attempts INTEGER, hits INTEGER, streak INTEGER)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS reviews(id TEXT PRIMARY KEY, stage INTEGER, due TEXT)"
            )
            db.execute(
                "INSERT INTO progress VALUES (?,1,?,?) ON CONFLICT(id) DO UPDATE SET attempts=attempts+1,hits=hits+?, streak=(streak+1)*?",
                (key, ok, ok, ok, ok),
            )
            previous = db.execute(
                "SELECT stage,due FROM reviews WHERE id=?", (key,)
            ).fetchone()
            stage, due = schedule(previous, ok, today or date.today())
            db.execute(
                "INSERT OR REPLACE INTO reviews VALUES(?,?,?)", (key, stage, due)
            )

    def rows(self):
        if not self.path.exists():
            return []
        with self._connect() as db:
            return db.execute(
                "SELECT * FROM progress ORDER BY streak, hits*1.0/attempts,id"
            ).fetchall()

    def due(self, today=None) -> list[str]:
        """Existing counters from earlier installations start due, without writes."""
        if not self.path.exists():
            return []
        with self._connect() as db:
            if not db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='reviews'"
            ).fetchone():
                return [row[0] for row in self.rows()]
            return [
                row[0]
                for row in db.execute(
                    """SELECT id FROM progress LEFT JOIN reviews USING (id)
                   WHERE due IS NULL OR due<=? ORDER BY due,streak,id""",
                    ((today or date.today()).isoformat(),),
                )
            ]

    def delete(self):
        self.path.unlink(missing_ok=True)
