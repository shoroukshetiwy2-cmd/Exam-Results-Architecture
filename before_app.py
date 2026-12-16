"""BEFORE version: intentionally slow, seat-only lookup for fake data only.

Starts a loopback API on port 8001 with its own temporary synthetic database.
Do not use it with actual student results. Run: python before_app.py
"""
import argparse
import tempfile
from pathlib import Path
from app import make_server
from baseline import BaselineRepository
from data import generate, import_csv
from service import ResultsService


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=600000)
    parser.add_argument("--port", type=int, default=8001)
    args = parser.parse_args()
    if args.rows < 1:
        parser.error("--rows must be positive")
    with tempfile.TemporaryDirectory() as tmp:
        csv_path = Path(tmp) / "fake.csv"
        db_path = Path(tmp) / "fake.db"
        print(f"Preparing {args.rows:,} synthetic rows...", flush=True)
        generate(csv_path, args.rows)
        import_csv(csv_path, db_path, args.rows)
        server = make_server(ResultsService(BaselineRepository(db_path)), args.port)
        print(f"BEFORE: http://127.0.0.1:{server.server_port}/results (synthetic records only)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()


if __name__ == "__main__":
    main()
