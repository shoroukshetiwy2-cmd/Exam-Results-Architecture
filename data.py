"""Synthetic data and safe, offline spreadsheet import."""
import csv
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

HEADERS = ["seat", "national_id", "score"]

def identity(i):
    return f"99{i:012d}"  # 14-digit synthetic ID; not a real person's ID

def score(i):
    return (i * 17) % 101

def generate(path, count):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        writer.writerows((str(i), identity(i), score(i)) for i in range(1, count + 1))

def import_csv(source, destination, expected_count=None):
    """Validate every row, then replace the old database only after success.
    Stop the HTTP server before importing/replacing the database.
    """
    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=destination.parent, suffix=".db")
    os.close(fd)
    try:
        with closing(sqlite3.connect(temp)) as db, db, open(source, newline="", encoding="utf-8-sig") as f:
            db.execute("CREATE TABLE results (seat TEXT NOT NULL, national_id TEXT NOT NULL, score INTEGER NOT NULL)")
            db.execute("CREATE UNIQUE INDEX seat_index ON results(seat)")
            db.execute("CREATE UNIQUE INDEX id_index ON results(national_id)")
            reader = csv.DictReader(f)
            if reader.fieldnames != HEADERS:
                raise ValueError("CSV must contain seat,national_id,score")
            count = 0
            for line, row in enumerate(reader, 2):
                seat, nid, raw_score = (row.get(k) or "" for k in HEADERS)
                if not (seat.isascii() and seat.isdecimal() and 1 <= len(seat) <= 9
                        and not seat.startswith("0") and nid.isascii() and nid.isdecimal()
                        and len(nid) == 14 and raw_score.isascii() and raw_score.isdecimal()
                        and 0 <= int(raw_score) <= 100 and None not in row):
                    raise ValueError(f"Invalid row {line}")
                try:
                    db.execute("INSERT INTO results VALUES (?, ?, ?)", (seat, nid, int(raw_score)))
                except sqlite3.IntegrityError as e:
                    raise ValueError(f"Duplicate seat or ID at row {line}") from e
                count += 1
            if not count or (expected_count is not None and count != expected_count):
                raise ValueError(f"Unexpected row count: {count}")
        os.replace(temp, destination)
        return count
    finally:
        Path(temp).unlink(missing_ok=True)

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    gen = sub.add_parser("generate")
    gen.add_argument("--csv", default="results.csv")
    gen.add_argument("--count", type=int, default=600000)
    imp = sub.add_parser("import")
    imp.add_argument("--csv", default="results.csv")
    imp.add_argument("--db", default="results.db")
    imp.add_argument("--expected-count", type=int, default=600000)
    args = p.parse_args()
    if args.command == "generate":
        if args.count < 1:
            p.error("count must be positive")
        generate(args.csv, args.count)
        print(f"Generated {args.count:,} synthetic rows.")
    else:
        print(f"Imported {import_csv(args.csv, args.db, args.expected_count):,} validated rows.")
