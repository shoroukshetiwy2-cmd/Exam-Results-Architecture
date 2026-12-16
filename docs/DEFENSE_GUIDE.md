# Defense guide (15 minutes)

## What to say
Our client is Exam Results. The site needs to serve 600,000 students on one release day. Our prototype uses a local modular monolith: Python API, policy/service, SQLite adapter and offline importer. We measured response time and whether wrong-ID requests disclosed a result.

## 0–3 minutes: run and show normal lookup
Open a terminal and run `python before_app.py` for the first version (port 8001, synthetic data only). In a separate terminal, run `python data.py generate`, `python data.py import`, then `python app.py` for the improved version (port 8000). Compare an incorrect national ID with the same seat on both ports.
In Postman import the included collection and send the Before and After correct/wrong identity requests. Input seat 5 and fake ID 99000000000005. Expected score 85.
Wrong identity gives HTTP 404 and no score. Unknown seat returns the same denial. Malformed injection-like input returns HTTP 400. No national ID is returned.

## 3–8 minutes: prove the improvement with numbers
Run `python benchmark.py` in a second terminal. It creates its own database and servers. The same 200 requests and 20 workers use before and after versions; p95 means the 95th percentile, i.e. at least 95% of measured requests completed within that latency. Before: full scan and seat-only lookup. After: unique seat index, parameterized query with both seat and ID.
Show before/after console outputs from your own laptop; take screenshots. Show `python -m unittest discover -s tests -v`.

## 8–11 minutes: architectural diagrams
Modules: static file organization. Runtime: which components interact during execution. Deployment: where they run physically. Sequence: ordering of messages for a result lookup.

## 11–15 minutes: before/after tactics and individual questions
Open `baseline.py` and `repository.py`. Explain the two actual differences: NOT INDEXED becomes an indexed query, and seat-only matching becomes seat plus national ID matching. The service returns 404 when no matching row exists. Show `docs/TACTIC_CHANGES.md` for the changed files. No separate change request is required.

Questions to know:
- Index: direct lookup avoids checking every row.
- Parameterized SQL: separates query from user-supplied data.
- Atomic import: validate before replacing the old results database.
- Trade-off: SQLite is easy and cheap, but limited for multi-machine production.
- Technical debt: count change frequency using Git; baseline.py was the most frequently changed Python file at the recorded checkpoint. It duplicates lookup logic and exists only for benchmark. Keep it clearly isolated and add contract tests; never ship it as a production route.
- Scope: results are fake, app is localhost only, load test is a local demonstration, not proof for all 600,000 simultaneous users.

Team: each person should explain code they actually understand and commit their own contribution (do not fabricate commits).
