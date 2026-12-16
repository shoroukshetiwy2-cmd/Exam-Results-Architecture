"""Indexed persistence adapter. The application never returns the national ID."""
import sqlite3
from pathlib import Path

class ResultsRepository:
    def __init__(self, db_path):
        self.uri = Path(db_path).resolve().as_uri() + "?mode=ro"

    def find(self, seat, national_id):
        db = sqlite3.connect(self.uri, uri=True)
        try:
            row = db.execute(
                "SELECT seat, score FROM results WHERE seat = ? AND national_id = ?",
                (seat, national_id)
            ).fetchone()
            return {"seat": row[0], "score": row[1]} if row else None
        finally:
            db.close()
