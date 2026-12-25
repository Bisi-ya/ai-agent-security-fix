"""The Approval Desk web server:  python -m desk

One page, no installs: it uses only Python's built-in web server and listens
only on your own computer (127.0.0.1).
"""

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import CUSTOMERS, Desk

PAGE = Path(__file__).with_name("page.html")
HOST, PORT = "127.0.0.1", 8765

desk = Desk()
lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, kind):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, payload, status=200):
        self._send(status, json.dumps(payload), "application/json")

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/state":
            with lock:
                jobs = [desk.to_json(job) for job in reversed(desk.jobs)]
            self._json({"jobs": jobs, "customers": CUSTOMERS})
        else:
            self._send(404, "Not found", "text/plain")

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        if size > 20000:
            return self._json({"error": "too big"}, 413)
        try:
            body = json.loads(self.rfile.read(size) or b"{}")
        except json.JSONDecodeError:
            return self._json({"error": "bad json"}, 400)
        with lock:
            if self.path == "/api/send":
                customer = body.get("customer", "")
                if customer not in CUSTOMERS:
                    return self._json({"error": "unknown customer"}, 400)
                desk.send(customer, str(body.get("message", "")))
            elif self.path == "/api/reset":
                desk.jobs.clear()
            elif self.path == "/api/decide":
                job_id = body.get("job")
                if not isinstance(job_id, int) or not 1 <= job_id <= len(desk.jobs):
                    return self._json({"error": "unknown job"}, 400)
                desk.decide(job_id, str(body.get("key", "")), body.get("approve") is True)
            else:
                return self._json({"error": "not found"}, 404)
        self._json({"ok": True})

    def log_message(self, *args):
        pass  # keep the terminal quiet


def main(open_browser=True):
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    url = f"http://{HOST}:{PORT}/"
    print(f"Approval Desk running at {url}  (press Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
