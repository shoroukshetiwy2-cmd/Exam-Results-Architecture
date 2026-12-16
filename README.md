# Exam Results

Software Architecture — Term 7. A small, local REST API for synthetic exam results.

Client 4: Exam results. Group: Shorouk Ahmed Wael, Hatem Tarek, Yasmine Mohamed.

## Two runnable versions

| Version | Command | Behavior |
|---|---|---|
| Before | `python before_app.py` | Port 8001; creates its own temporary synthetic data, scans the table, accepts a wrong national ID if the seat exists. Benchmark/demo only. |
| After | `python app.py` | Port 8000; loads the prepared synthetic database, uses the seat index and checks both seat and ID. |

The change applied between these versions is the performance and privacy improvement. The full benchmark runs both using the same input and machine. See `docs/TACTIC_CHANGES.md` for the actual changes applied before and after the tactics. No separate change request is required.

## Run the improved version on your own laptop

Install Python 3.10 or later. Open a terminal in this folder (no pip packages needed).

```bash
python data.py generate
python data.py import
python app.py
```

Use Postman (import `ExamResults.postman_collection.json`) or another HTTP client. The app listens only on 127.0.0.1:8000. Use the synthetic IDs below, never actual student information.

- GET http://127.0.0.1:8000/health
- POST http://127.0.0.1:8000/results, body (raw JSON):
  `{"seat":"5","national_id":"99000000000005"}`
  -> 200, `{"seat":"5","score":85}`
- Wrong ID: `{"seat":"5","national_id":"99000000000006"}` -> 404 (no result).
- Attack test: `{"seat":"1' OR '1'='1","national_id":"99000000000001"}` -> 400.
- Release gate: stop server, then run `python app.py --release-at 2099-01-01T09:00:00+02:00`. Lookups return 503 until the release time. For demo, omit the option.
- Run the import offline with the API stopped. `data.py import` expects exactly 600,000 rows by default and validates before replacing the database. The CSV can be generated or exported from a spreadsheet.

## Measure before and after

```bash
python -m unittest discover -s tests -v
python benchmark.py
```

The baseline launcher deliberately cannot accept a real database. Compare the same Postman request against port 8001 and port 8000. The benchmark generates its own temporary fake data, starts independent loopback servers on ephemeral ports, and runs the same 200 valid requests with 20 concurrent workers and 200 wrong-ID requests against both versions. It calculates end-to-end HTTP latency p95 and writes `evidence/benchmark.json`; use the same laptop for both versions and capture your own screenshots. No external services needed. Baseline is intentionally deficient and is benchmark-only; it is never started by app.py.

## Code map

| File | What it does |
|---|---|
| app.py | Thin HTTP layer: input body, JSON response, headers and local server. |
| service.py | Input validation, release gate, uniform denial. |
| repository.py | Read-only indexed lookup using both credentials and parameterized SQL. |
| before_app.py | Standalone synthetic baseline launcher on port 8001. |
| baseline.py | Benchmark-only full scan with seat-only matching. |
| data.py | Generate synthetic CSV, validate and atomically import into SQLite. |
| benchmark.py | Same end-to-end HTTP workload for baseline and improved design. |
| tests/test_app.py | Correct identity, denial, malformed request, release and import tests. |

## Scope and limitations

This is an educational localhost prototype, not a production public results portal. The benchmark proves only the stated local workload, not all 600,000 students accessing at once. The IDs are synthetic, stored in the local database as text, and the API uses HTTP on loopback. Production needs TLS, stronger identity verification, rate limiting, protected storage, monitoring, backup and capacity tests. Peer review must be based on another group’s actual design; see docs for the worksheet.
