"""Intentionally weak baseline, for synthetic benchmark only.
Never used by the normal app; no real data is permitted in the benchmark.
"""
import sqlite3

class BaselineRepository:
    def __init__(self, db_path):
        self.db_path = db_path

    def find(self, seat, national_id):
        # Before improvements: full-table scan and seat-only matching.
        db = sqlite3.connect(self.db_path)
        try:
            row = db.execute(
                "SELECT seat, score FROM results NOT INDEXED WHERE seat = ?",
                (seat,)
            ).fetchone()
        finally:
            db.close()
        return {"seat": row[0], "score": row[1]} if row else None
