# Changes before and after applying tactics

Client 4 — Exam Results. This is the update required by the TA: the changes between the baseline and the improved version, not a separate change request.

## Tactic 1: improve performance using indexed lookup

Before (`baseline.py`): the query deliberately performs a full table scan on the 600,000 synthetic records:
```python
"SELECT seat, score FROM results NOT INDEXED WHERE seat = ?",
(seat,)
```

After (`repository.py`): the read-only database query uses an index and requires both credentials.
```python
"SELECT seat, score FROM results WHERE seat = ? AND national_id = ?",
(seat, national_id)
```
`data.py` creates unique indexes for seat and national ID when it imports the database. The two versions use the same indexed database for a controlled comparison; only the baseline explicitly disables indexes during lookup.

## Tactic 2: verify identity before returning results

Before: the seat number alone selects the score; a syntactically valid incorrect national ID is ignored. After: both the seat and national ID must match in the same parameterized query. `service.py` returns HTTP 404 without a score when no matching record exists. Valid input checks and the HTTP layer are shared by both versions, so the measured privacy improvement specifically comes from matching both credentials.

## File changes

Actual Git comparison from the baseline commit to the improvement commit: `git diff --name-status cd625b7 5056483` adds app.py, repository.py, and service.py. The other files below are baseline or supporting/evidence files, not all files changed in that specific commit.

| File | Before | After |
|---|---|---|
| baseline.py | Full table scan; seat-only matching | Retained only as synthetic baseline for comparison. |
| repository.py | No indexed, identity-matching lookup in baseline | Added read-only, indexed lookup requiring both identifiers. |
| data.py | Same synthetic records used in both measurements | Creates unique indexes; validates spreadsheet rows before atomic replacement. |
| app.py / before_app.py | Baseline launcher wires BaselineRepository | Improved launcher wires ResultsRepository; same HTTP API. |
| service.py | Shared validation and uniform no-result response | Uses the improved repository to reject wrong-ID requests. |
| benchmark.py | Measures baseline with identical requests | Measures improved version, compares latency and unauthorized disclosures. |
| tests/test_app.py | Baseline failure is demonstrated by benchmark | Unit tests verify valid identity, mismatched ID, bad input, release and import. |

## Measured evidence

- Same local execution environment, 600,000 synthetic rows, 200 valid requests and 200 wrong-ID attempts, 20 workers.
- p95 latency: 385.16 ms before, 82.10 ms after (78.7% reduction).
- Wrong-ID disclosures: 200/200 before, 0/200 after.
- Correct valid responses: 200/200 for each version.
- This is a controlled local proof-of-concept, not a nationwide capacity test.

Run `python before_app.py` for the baseline on port 8001 and `python app.py` (after generating/importing the data) for the improved application on port 8000. Run `python benchmark.py` for the fair measurement. Capture actual screenshots on the presentation laptop.
