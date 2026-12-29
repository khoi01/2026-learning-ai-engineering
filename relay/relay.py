"""Egress relay that forwards sandbox requests to JSONPlaceholder and nowhere else."""

import http.client
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = "jsonplaceholder.typicode.com"
ALLOWED_PATH = re.compile(
    r"/(posts|comments|albums|photos|todos|users)(/\d{1,6})?(/(posts|comments|albums|photos|todos))?/?(\?[\w%=&,.+~-]*)?")
ALLOWED_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE"}
MAX_REQUEST = 16 * 1024
MAX_RESPONSE = 2 * 1024 * 1024
TIMEOUT = 6

_lock = threading.Lock()
_conn = None


def forward(method, path, body, content_type):
    """Send one request upstream, reusing the TLS connection."""
    global _conn
    headers = {"Accept": "application/json", "User-Agent": "python-roadmap-learning/1.0"}
    if body:
        headers["Content-Type"] = content_type
    with _lock:
        for attempt in range(2):
            if _conn is None:
                _conn = http.client.HTTPSConnection(UPSTREAM, timeout=TIMEOUT)
            try:
                _conn.request(method, path, body=body or None, headers=headers)
                resp = _conn.getresponse()
                data = resp.read(MAX_RESPONSE + 1)
                if len(data) > MAX_RESPONSE:
                    raise OSError("response too large")
                return resp.status, resp.getheader("Content-Type", "application/json"), data
            except (http.client.RemoteDisconnected, BrokenPipeError, ConnectionResetError):
                _conn.close()
                _conn = None
                if attempt:
                    raise
            except Exception:
                _conn.close()
                _conn = None
                raise


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def _reply(self, status, data, content_type="application/json", offline=False):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        if offline:
            self.send_header("X-Relay-Offline", "1")
        self.end_headers()
        self.wfile.write(data)

    def _handle(self):
        if self.command == "GET" and self.path == "/health":
            return self._reply(200, b'{"status": "ok"}')
        if self.command not in ALLOWED_METHODS or not ALLOWED_PATH.fullmatch(self.path):
            return self._reply(404, b"{}")
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_REQUEST:
            return self._reply(413, b'{"error": "request too large"}')
        body = self.rfile.read(length)
        content_type = self.headers.get("Content-Type", "application/json")
        content_type = ("application/x-www-form-urlencoded" if "form-urlencoded" in content_type
                        else "application/json; charset=UTF-8")
        try:
            status, kind, data = forward(self.command, self.path, body, content_type)
        except (OSError, http.client.HTTPException, ValueError) as exc:
            print(f"upstream unavailable: {exc!r}", flush=True)
            return self._reply(502, b"{}", offline=True)
        # Rate limiting or blocking by the upstream service counts as offline.
        if status == 429 or (status >= 403 and "json" not in kind):
            return self._reply(502, b"{}", offline=True)
        self._reply(status, data, kind)

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = _handle


if __name__ == "__main__":
    print(f"Relay for {UPSTREAM} listening on 8080", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
