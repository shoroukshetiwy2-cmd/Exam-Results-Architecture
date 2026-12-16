"""Result lookup and identity policy, independent of HTTP."""
from datetime import datetime, timezone

class ResultsService:
    def __init__(self, repository, release_at=None):
        self.repository = repository
        self.release_at = release_at

    def lookup(self, payload):
        if self.release_at and datetime.now(timezone.utc) < self.release_at:
            return 503, {"error": "Results are not released"}
        if not isinstance(payload, dict):
            return 400, {"error": "Invalid request"}
        seat, nid = payload.get("seat"), payload.get("national_id")
        if not (isinstance(seat, str) and seat.isascii() and seat.isdecimal()
                and 1 <= len(seat) <= 9 and not seat.startswith("0")
                and isinstance(nid, str) and nid.isascii() and nid.isdecimal()
                and len(nid) == 14):
            return 400, {"error": "Invalid request"}
        result = self.repository.find(seat, nid)
        if result is None:
            # Same response for unknown seat and mismatched ID.
            return 404, {"error": "Result not found"}
        return 200, result
