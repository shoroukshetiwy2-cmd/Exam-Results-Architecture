"""Run equivalent before and after HTTP workloads on one machine, using only generated fake data."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import platform
import random
import tempfile
import threading
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from app import make_server
from baseline import BaselineRepository
from data import generate, identity, score, import_csv
from repository import ResultsRepository
from service import ResultsService

def request(port, payload):
    start = time.perf_counter()
    req = Request(f"http://127.0.0.1:{port}/results", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=60) as response:
            status, body = response.status, json.load(response)
    except HTTPError as error:
        status, body = error.code, json.load(error)
    return (time.perf_counter() - start) * 1000, status, body

def run(repo, seats, workers):
    server = make_server(ResultsService(repo), 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_port
    try:
        def valid(i):
            return request(port, {"seat": str(i), "national_id": identity(i)})
        def wrong(i):
            return request(port, {"seat": str(i), "national_id": "88000000000000"})
        valid(seats[0])  # warm-up, excluded
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=workers) as pool:
            responses = list(pool.map(valid, seats))
        elapsed = time.perf_counter() - start
        with ThreadPoolExecutor(max_workers=workers) as pool:
            unauthorized = list(pool.map(wrong, seats))
        malformed = request(port, {"seat": "1' OR '1'='1", "national_id": identity(1)})
        ordered = sorted(r[0] for r in responses)
        return {
            "valid_correct": sum(s == 200 and b == {"seat": str(i), "score": score(i)} for i, (_, s, b) in zip(seats, responses)),
            "requests": len(seats),
            "p95_ms": round(ordered[math.ceil(.95 * len(ordered)) - 1], 2),
            "mean_ms": round(sum(ordered) / len(ordered), 2),
            "elapsed_s": round(elapsed, 3),
            "requests_per_second": round(len(seats) / elapsed, 2),
            "unauthorized_leaks": sum("score" in b for _, _, b in unauthorized),
            "unauthorized_denied": sum(s == 404 for _, s, _ in unauthorized),
            "malformed_status": malformed[1],
        }
    finally:
        server.shutdown()
        server.server_close()
        thread.join()

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=int, default=600000)
    p.add_argument("--requests", type=int, default=200)
    p.add_argument("--workers", type=int, default=20)
    p.add_argument("--output", default="evidence/benchmark.json")
    args = p.parse_args()
    if min(args.rows, args.requests, args.workers) < 1:
        p.error("All counts must be positive.")
    with tempfile.TemporaryDirectory() as tmp:
        csv, db = Path(tmp) / "fake.csv", Path(tmp) / "fake.db"
        print(f"Preparing {args.rows:,} synthetic rows ...", flush=True)
        generate(csv, args.rows)
        import_csv(csv, db, args.rows)
        rng = random.Random(19)
        seats = [rng.randint(1, args.rows) for _ in range(args.requests)]
        report = {"machine": platform.platform(), "python": platform.python_version(),
                  "rows": args.rows, "workers": args.workers, "requests": args.requests,
                  "method": "Local HTTP POST /results; one warm-up; same seeded seat sequence; p95 nearest rank."}
        for label, repo in (("before", BaselineRepository(db)), ("after", ResultsRepository(db))):
            print(f"Running {label} ...", flush=True)
            report[label] = run(repo, seats, args.workers)
            print(json.dumps(report[label], indent=2), flush=True)
        report["after_passes"] = (
            report["after"]["valid_correct"] == args.requests
            and report["after"]["p95_ms"] <= 300
            and report["after"]["unauthorized_leaks"] == 0
            and report["after"]["unauthorized_denied"] == args.requests
            and report["after"]["malformed_status"] == 400)
        path = Path(args.output)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(report, indent=2) + "\n")
        print("Top scenarios:", "PASS" if report["after_passes"] else "FAIL", flush=True)
        print(f"Saved {path}")

if __name__ == "__main__":
    main()
