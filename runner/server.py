"""Small HTTP service exposing the executor to the Flask app."""

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import executor

MAX_BODY = 256 * 1024
MAX_BATCH = 6


class Handler(BaseHTTPRequestHandler):
    timeout = 600

    def _send(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send(200, {"status": "ok", "isolated": executor.isolated()})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/execute":
            return self._send(404, {"error": "not found"})
        peer = self.client_address[0]
        if executor.isolated() and peer in ("127.0.0.1", self.connection.getsockname()[0]):
            # Sandboxed code must not queue jobs of its own.
            return self._send(403, {"error": "forbidden"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= MAX_BODY:
                return self._send(413, {"error": "request too large"})
            jobs = json.loads(self.rfile.read(length))["jobs"]
            if not isinstance(jobs, list) or not 0 < len(jobs) <= MAX_BATCH:
                raise ValueError
            jobs = [
                {"code": str(j["code"]), "stdin": str(j.get("stdin", "")),
                 "mode": "check" if j.get("mode") == "check" else "live",
                 "check": str(j.get("check", "")),
                 "helpers": [str(h) for h in (j.get("helpers") or [])],
                 "files": {str(k): str(v) for k, v in (j.get("files") or {}).items()}}
                for j in jobs
            ]
        except (ValueError, KeyError, TypeError, AttributeError):
            return self._send(400, {"error": "invalid request"})

        results = []
        try:
            for job in jobs:
                result = executor.execute(**job)
                results.append(result)
                if result["status"] != "ok":
                    break  # No need to run the remaining cases.
        except (ValueError, UnicodeError):
            return self._send(400, {"error": "invalid code"})
        except Exception as exc:  # Fail closed if cleanup breaks.
            print(f"executor failure: {exc!r}", flush=True)
            self._send(500, {"error": "executor failure"})
            os._exit(1)
        self._send(200, {"results": results})

    def log_message(self, fmt, *args):
        if "/health" not in self.path:
            super().log_message(fmt, *args)


if __name__ == "__main__":
    if os.environ.get("RUNNER_REQUIRE_ISOLATION") == "1" and not executor.isolated():
        raise SystemExit("The runner must start as root so it can drop privileges.")
    port = int(os.environ.get("RUNNER_PORT", "8000"))
    print(f"Runner listening on {port} (isolated={executor.isolated()})", flush=True)
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.daemon_threads = True
    server.serve_forever()
