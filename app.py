"""Local HTTP API. Run: python app.py --db results.db"""
import argparse
import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from repository import ResultsRepository
from service import ResultsService

class LocalServer(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True

def make_server(service, port=8000):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # Do not write student requests or identities to logs.

        def respond(self, status, body):
            content = json.dumps(body, separators=(",", ":")).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.path == "/health":
                self.respond(200, {"status": "ok"})
            else:
                self.respond(404, {"error": "Not found"})

        def do_POST(self):
            if self.path != "/results":
                self.respond(404, {"error": "Not found"})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 1 <= size <= 4096:
                    raise ValueError()
                payload = json.loads(self.rfile.read(size))
            except (ValueError, UnicodeError):
                self.respond(400, {"error": "Invalid request"})
                return
            try:
                status, body = service.lookup(payload)
            except Exception:
                status, body = 503, {"error": "Service unavailable"}
            self.respond(status, body)
    return LocalServer(("127.0.0.1", port), Handler)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="results.db")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--release-at", help="ISO-8601 date with timezone, e.g. 2027-06-20T09:00:00+03:00")
    args = parser.parse_args()
    if not Path(args.db).is_file():
        parser.error("Database missing. Run data.py generate then data.py import.")
    release = datetime.fromisoformat(args.release_at) if args.release_at else None
    if release and release.tzinfo is None:
        parser.error("release time must include timezone")
    server = make_server(ResultsService(ResultsRepository(args.db), release), args.port)
    print(f"Results API: http://127.0.0.1:{server.server_port}/health")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

if __name__ == "__main__":
    main()
