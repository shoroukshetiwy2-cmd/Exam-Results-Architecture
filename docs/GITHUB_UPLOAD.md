# GitHub and version walkthrough

Public repository: https://github.com/shoroukshetiwy2-cmd/Exam-Results-Architecture

The source tree has two runnable entry points:
- `python before_app.py` — baseline (port 8001, synthetic data only).
- `python data.py generate`, `python data.py import`, `python app.py` — improved version (port 8000).
- `python benchmark.py` — runs the identical benchmark against both versions.

Use the local ZIP for the full architecture report, diagrams, evidence and original local Git history.
For the defense, each member must make and push their own real contributions. See TACTIC_CHANGES.md for the real changes applied between the baseline and the improved version.
