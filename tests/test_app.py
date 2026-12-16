import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from data import generate, identity, score, import_csv
from repository import ResultsRepository
from service import ResultsService

class ResultTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.csv = Path(self.temp.name) / "data.csv"
        self.db = Path(self.temp.name) / "data.db"
        generate(self.csv, 20)
        import_csv(self.csv, self.db, 20)
        self.repo = ResultsRepository(self.db)
        self.svc = ResultsService(self.repo)

    def test_valid_identity(self):
        status, body = self.svc.lookup({"seat": "5", "national_id": identity(5)})
        self.assertEqual((status, body["score"]), (200, score(5)))
        self.assertNotIn("national_id", body)

    def test_wrong_identity_and_unknown_seat_identical(self):
        a = self.svc.lookup({"seat": "5", "national_id": identity(6)})
        b = self.svc.lookup({"seat": "999", "national_id": identity(6)})
        self.assertEqual(a, b)
        self.assertEqual(a[0], 404)

    def test_malformed_and_injection(self):
        for seat in ("1 OR 1=1", "1' OR '1'='1", "", 1, "0001"):
            self.assertEqual(self.svc.lookup({"seat": seat, "national_id": identity(1)})[0], 400)

    def test_release_gate(self):
        future = datetime.now(timezone.utc) + timedelta(hours=1)
        self.assertEqual(ResultsService(self.repo, future).lookup({"seat": "1", "national_id": identity(1)})[0], 503)

    def test_invalid_import_preserves_old_database(self):
        previous = self.db.read_bytes()
        self.csv.write_text("seat,national_id,score\n1,99000000000001,90\n1,99000000000002,80\n")
        with self.assertRaises(ValueError):
            import_csv(self.csv, self.db, 2)
        self.assertEqual(self.db.read_bytes(), previous)

    def test_incorrect_row_count(self):
        with self.assertRaises(ValueError):
            import_csv(self.csv, self.db, 21)

if __name__ == "__main__":
    unittest.main()
