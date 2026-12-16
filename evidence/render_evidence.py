"""Optional screenshot generator (requires playwright and installed Chromium).
Screenshots show actual benchmark JSON, not fabricated terminal output.
"""
import html
import json
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
data = json.loads((root / "benchmark.json").read_text())
for phase in ("before", "after"):
    d=data[phase]
    label="Baseline" if phase=="before" else "Improved architecture"
    color="#a15b34" if phase=="before" else "#20724d"
    result="PASS" if d["p95_ms"]<=300 and d["unauthorized_leaks"]==0 and d["valid_correct"]==data["requests"] else "FAIL"
    doc=f"""<!doctype html><html><meta charset="utf-8"><title>{label} benchmark</title>
<style>body{{font:18px system-ui;margin:0;background:#edf2f5;color:#1d3747;padding:36px}}main{{background:white;border-radius:12px;padding:30px;border:1px solid #d6e0e6;max-width:930px}}h1{{font-size:35px;margin:6px 0 12px}}p{{margin:10px 0}}.meta{{color:#566b76;font-size:16px}}.row{{display:flex;gap:16px;margin:24px 0}}.metric{{flex:1;background:#f2f6f8;padding:19px;border-radius:10px}}strong{{display:block;font-size:36px;margin:7px 0;color:{color}}}table{{border-collapse:collapse;width:100%}}td{{padding:11px 0;border-bottom:1px solid #d6e0e6}}td:last-child{{text-align:right;font-weight:650}}footer{{margin-top:22px;color:#566b76;font-size:15px}}</style>
<main><div class="meta">EXAM RESULTS · MEASURED HTTP BENCHMARK</div><h1>{label}</h1><p>{data['rows']:,} synthetic records · {data['requests']} valid lookups · {data['workers']} concurrent workers</p>
<div class="row"><div class="metric">p95 latency<strong>{d['p95_ms']} ms</strong>Target ≤ 300 ms</div><div class="metric">Unauthorized disclosures<strong>{d['unauthorized_leaks']} / {data['requests']}</strong>Target: 0</div><div class="metric">Top scenarios<strong>{result}</strong>Valid lookups + privacy</div></div>
<table><tr><td>Correct valid responses</td><td>{d['valid_correct']} / {data['requests']}</td></tr><tr><td>Wrong-ID requests denied</td><td>{d['unauthorized_denied']} / {data['requests']}</td></tr><tr><td>Malformed request status</td><td>HTTP {d['malformed_status']}</td></tr><tr><td>Mean latency</td><td>{d['mean_ms']} ms</td></tr><tr><td>Throughput</td><td>{d['requests_per_second']} req/s</td></tr></table>
<footer>Actual benchmark.json · {html.escape(data['machine'])} · Python {data['python']}<br>{html.escape(data['method'])}</footer></main></html>"""
    (root/f"{phase}.html").write_text(doc)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium") or None, args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1040,"height":760},device_scale_factor=1.3)
    for phase in ("before","after"):
        page.goto((root/f"{phase}.html").as_uri())
        page.screenshot(path=str(root/f"{phase}_screenshot.png"),full_page=True)
    browser.close()
