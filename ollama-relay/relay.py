"""Relay that lets sandbox runs call Ollama, limited to chatting with one model.

Learner code only chooses the messages, the system prompt, the sampling
options and whether to ask for JSON. Everything else is decided here.
"""

import http.client
import json
import os
import queue
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = os.environ.get("OLLAMA_HOST", "ollama:11434")
MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:0.5b")
MAX_BODY = 16 * 1024
MAX_MESSAGES = 12
MAX_CHARS = 4000          # All message text together
MAX_PREDICT = 160         # Longest reply, in tokens
MAX_REPLY = 1_000_000
TIMEOUT = 90
KEEP = {"temperature": (0, 2), "top_p": (0, 1), "top_k": (1, 100), "seed": (-(2**31), 2**31 - 1)}

_pool = queue.Queue()


def _connection():
    try:
        return _pool.get_nowait()
    except queue.Empty:
        return http.client.HTTPConnection(UPSTREAM, timeout=TIMEOUT)


def upstream_ready():
    conn = _connection()
    try:
        conn.request("GET", "/api/tags")
        resp = conn.getresponse()
        models = json.loads(resp.read()).get("models", [])
        _pool.put(conn)
        return any(m.get("name") == MODEL or m.get("model") == MODEL for m in models)
    except (OSError, http.client.HTTPException, ValueError):
        conn.close()
        return False


def clean(payload):
    """Return a safe Ollama /api/chat request, or raise ValueError."""
    if not isinstance(payload, dict):
        raise ValueError("send a JSON object")
    raw = payload.get("messages")
    if not isinstance(raw, list) or not 0 < len(raw) <= MAX_MESSAGES:
        raise ValueError(f"send between 1 and {MAX_MESSAGES} messages")
    messages, size = [], 0
    for m in raw:
        if (not isinstance(m, dict) or m.get("role") not in ("system", "user", "assistant")
                or not isinstance(m.get("content"), str)):
            raise ValueError("each message needs a role of system, user or assistant and text content")
        size += len(m["content"])
        messages.append({"role": m["role"], "content": m["content"]})
    if size > MAX_CHARS:
        raise ValueError(f"keep the messages under {MAX_CHARS} characters in total")

    options = {}
    given = payload.get("options") or {}
    if not isinstance(given, dict):
        raise ValueError("options must be an object")
    for key, (low, high) in KEEP.items():
        if key in given:
            value = given[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
                raise ValueError(f"{key} must be a number from {low} to {high}")
            options[key] = int(value) if key in ("top_k", "seed") else value
    predict = given.get("num_predict", MAX_PREDICT)
    if isinstance(predict, bool) or not isinstance(predict, int) or predict == 0:
        raise ValueError("num_predict must be a positive whole number")
    options["num_predict"] = MAX_PREDICT if predict < 0 else min(predict, MAX_PREDICT)

    request = {"model": MODEL, "messages": messages, "options": options, "stream": False, "keep_alive": "10m"}
    fmt = payload.get("format")
    if fmt is not None:
        if fmt != "json" and not (isinstance(fmt, dict) and len(json.dumps(fmt)) <= 2000):
            raise ValueError('format must be "json" or a small JSON schema')
        request["format"] = fmt
    return request


def generate(payload):
    body = json.dumps(payload)
    conn = _connection()
    try:
        conn.request("POST", "/api/chat", body, {"Content-Type": "application/json"})
        resp = conn.getresponse()
        data = resp.read(MAX_REPLY + 1)
        if len(data) > MAX_REPLY:
            raise OSError("reply too large")
    except (OSError, http.client.HTTPException):
        conn.close()
        raise
    _pool.put(conn)
    if resp.status != 200:
        raise OSError(f"ollama returned {resp.status}")
    reply = json.loads(data)
    return {
        "model": MODEL,
        "message": {"role": "assistant", "content": reply.get("message", {}).get("content", "")},
        "done": True,
        "done_reason": reply.get("done_reason", "stop"),
        "prompt_eval_count": reply.get("prompt_eval_count", 0),
        "eval_count": reply.get("eval_count", 0),
    }


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def _reply(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            return self._reply(200, {"status": "ok"})
        if self.path == "/status":
            return self._reply(200, {"ready": upstream_ready(), "model": MODEL})
        if self.path.rstrip("/") == "/api/tags":
            return self._reply(200, {"models": [{"name": MODEL, "model": MODEL}]})
        self._reply(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/chat":
            return self._reply(404, {"error": "This practice server only supports /api/chat."})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= MAX_BODY:
                return self._reply(413, {"error": "The request is too large."})
            request = clean(json.loads(self.rfile.read(length)))
        except (ValueError, TypeError) as exc:
            return self._reply(400, {"error": str(exc) or "Send valid JSON."})
        try:
            self._reply(200, generate(request))
        except (OSError, http.client.HTTPException, ValueError, socket.timeout) as exc:
            print(f"ollama unavailable: {exc!r}", flush=True)
            self._reply(503, {"error": "The language model is not ready. Try again in a moment."})

    def log_message(self, fmt, *args):
        if "/health" not in self.path and "/status" not in self.path:
            super().log_message(fmt, *args)


if __name__ == "__main__":
    print(f"Ollama relay for {MODEL} listening on 8080", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
