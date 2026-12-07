"""Lightweight HTTP server exposing the fresher job feed API and static frontend."""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from jobfeed.feed import load, search

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = ROOT_DIR / "data" / "jobs.json"
INDEX_PATH = ROOT_DIR / "index.html"
LOGO_PATH = ROOT_DIR / "beepLogo.svg"


def _parse_bool(value, default=True):
    if value is None:
        return default
    v = str(value).strip().lower()
    if v in {"false", "0", "no"}:
        return False
    if v in {"true", "1", "yes"}:
        return True
    return default


def make_handler(data_path=DEFAULT_DATA_PATH):
    """Create a request handler bound to a job dataset path."""
    data_file = Path(data_path)

    class JobFeedHandler(BaseHTTPRequestHandler):
        def _send_bytes(self, status, body, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status, payload):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send_bytes(status, body, "application/json; charset=utf-8")

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

        def do_GET(self):
            parsed = urlsplit(self.path)
            route = parsed.path.rstrip("/") or "/"
            params = parse_qs(parsed.query, keep_blank_values=False)

            if route == "/jobs":
                city = params.get("city", [None])[0]
                q = params.get("q", params.get("role_contains", [None]))[0]
                fresher_only = _parse_bool(params.get("fresher_only", [None])[0], default=True)
                jobs = load(data_file)
                results = search(jobs, city=city, role_contains=q, fresher_only=fresher_only)
                self._send_json(200, results)
                return

            if route == "/health":
                self._send_json(200, {"status": "ok"})
                return

            if route == "/data/jobs.json" and data_file.exists():
                self._send_bytes(200, data_file.read_bytes(), "application/json; charset=utf-8")
                return

            if route in {"/", "/index.html"} and INDEX_PATH.exists():
                self._send_bytes(200, INDEX_PATH.read_bytes(), "text/html; charset=utf-8")
                return

            if route == "/beepLogo.svg" and LOGO_PATH.exists():
                self._send_bytes(200, LOGO_PATH.read_bytes(), "image/svg+xml; charset=utf-8")
                return

            self._send_json(404, {"error": "Not found"})

        def log_message(self, format, *args):
            # Keep server output concise unless explicitly debugging.
            return

    return JobFeedHandler


def create_server(host="127.0.0.1", port=8000, data_path=DEFAULT_DATA_PATH):
    """Instantiate a threaded HTTP server for the job feed API."""
    return ThreadingHTTPServer((host, port), make_handler(data_path=data_path))


def main():
    parser = argparse.ArgumentParser(description="Serve the fresher job feed HTTP API.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    parser.add_argument("--data", default=str(DEFAULT_DATA_PATH))
    args = parser.parse_args()

    server = create_server(host=args.host, port=args.port, data_path=args.data)
    print(f"Serving fresher job feed on http://{args.host}:{args.port} (GET /jobs)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
