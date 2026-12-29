"""Relay that lets sandbox runs use one local model.

Learner code may list the model, read its details, generate, chat, stream
and ask for a tool call. Pulling, creating or deleting models stays blocked.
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
MAX_CHARS = 4000
MAX_PREDICT = 160
MAX_REPLY = 1_000_000
TIMEOUT = 90
KEEP = {"temperature": (0, 2), "top_p": (0, 1), "top_k": (1, 100), "seed": (-(2**31), 2**31 - 1)}
ROLES = {"system", "user", "assistant", "tool"}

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


def _options(given):
    if given is None:
        given = {}
    if not isinstance(given, dict):
        raise ValueError("options must be an object")
    options = {}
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
    return options


def _format(payload):
    fmt = payload.get("format")
    if fmt is None:
        return None
    if fmt != "json" and not (isinstance(fmt, dict) and len(json.dumps(fmt)) <= 2000):
        raise ValueError('format must be "json" or a small JSON schema')
    return fmt


def _tools(payload):
    tools = payload.get("tools")
    if tools is None:
        return None
    if not isinstance(tools, list) or not 0 < len(tools) <= 4:
        raise ValueError("send between 1 and 4 tools")
    cleaned = []
    for tool in tools:
        function = tool.get("function") if isinstance(tool, dict) else None
        if not isinstance(function, dict) or not isinstance(function.get("name"), str):
            raise ValueError("each tool needs a function name")
        if len(json.dumps(tool)) > 1500:
            raise ValueError("keep each tool small")
        cleaned.append({
            "type": "function",
            "function": {
                "name": function["name"][:80],
                "description": str(function.get("description", ""))[:300],
                "parameters": function.get("parameters") if isinstance(function.get("parameters"), dict) else {},
            },
        })
    return cleaned


def clean_chat(payload):
    if not isinstance(payload, dict):
        raise ValueError("send a JSON object")
    raw = payload.get("messages")
    if not isinstance(raw, list) or not 0 < len(raw) <= MAX_MESSAGES:
        raise ValueError(f"send between 1 and {MAX_MESSAGES} messages")
    messages, size = [], 0
    for m in raw:
        if not isinstance(m, dict) or m.get("role") not in ROLES or not isinstance(m.get("content"), str):
            raise ValueError("each message needs a role of system, user, assistant or tool and text content")
        size += len(m["content"])
        item = {"role": m["role"], "content": m["content"]}
        if m.get("role") == "tool" and isinstance(m.get("tool_name"), str):
            item["tool_name"] = m["tool_name"][:80]
        if m.get("role") == "assistant" and isinstance(m.get("tool_calls"), list):
            item["tool_calls"] = m["tool_calls"][:4]
        messages.append(item)
    if size > MAX_CHARS:
        raise ValueError(f"keep the messages under {MAX_CHARS} characters in total")
    request = {
        "model": MODEL,
        "messages": messages,
        "options": _options(payload.get("options")),
        "stream": bool(payload.get("stream")),
        "keep_alive": "10m",
    }
    fmt = _format(payload)
    if fmt is not None:
        request["format"] = fmt
    tools = _tools(payload)
    if tools is not None:
        request["tools"] = tools
    return request


def clean_generate(payload):
    if not isinstance(payload, dict):
        raise ValueError("send a JSON object")
    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("send a prompt")
    if len(prompt) > MAX_CHARS:
        raise ValueError(f"keep the prompt under {MAX_CHARS} characters")
    request = {
        "model": MODEL,
        "prompt": prompt,
        "options": _options(payload.get("options")),
        "stream": bool(payload.get("stream")),
        "keep_alive": "10m",
    }
    system = payload.get("system")
    if system is not None:
        if not isinstance(system, str) or len(system) > 1000:
            raise ValueError("system must be text under 1000 characters")
        request["system"] = system
    fmt = _format(payload)
    if fmt is not None:
        request["format"] = fmt
    return request


def _upstream(path, payload, stream=False):
    body = json.dumps(payload)
    conn = http.client.HTTPConnection(UPSTREAM, timeout=TIMEOUT) if stream else _connection()
    try:
        conn.request("POST", path, body, {"Content-Type": "application/json"})
        resp = conn.getresponse()
        if stream:
            return conn, resp
        data = resp.read(MAX_REPLY + 1)
        if len(data) > MAX_REPLY:
            raise OSError("reply too large")
    except (OSError, http.client.HTTPException):
        conn.close()
        raise
    if not stream:
        _pool.put(conn)
    if resp.status != 200:
        raise OSError(f"ollama returned {resp.status}")
    return json.loads(data)


def _timings(reply):
    return {key: reply.get(key, 0) for key in (
        "total_duration", "load_duration", "prompt_eval_count", "prompt_eval_duration",
        "eval_count", "eval_duration",
    )}


def chat_reply(reply):
    message = reply.get("message") or {}
    out = {
        "model": MODEL,
        "message": {"role": "assistant", "content": message.get("content", "")},
        "done": True,
        "done_reason": reply.get("done_reason", "stop"),
        **_timings(reply),
    }
    if message.get("tool_calls"):
        out["message"]["tool_calls"] = message["tool_calls"]
    return out


def generate_reply(reply):
    return {
        "model": MODEL,
        "response": reply.get("response", ""),
        "done": True,
        "done_reason": reply.get("done_reason", "stop"),
        **_timings(reply),
    }


def show_model():
    reply = _upstream("/api/show", {"model": MODEL})
    details = reply.get("details") or {}
    return {
        "modelfile": reply.get("modelfile", ""),
        "details": {
            "family": details.get("family", ""),
            "parameter_size": details.get("parameter_size", ""),
            "quantization_level": details.get("quantization_level", ""),
        },
    }


class Handler(BaseHTTPRequestHandler):
    timeout = 90

    def _reply(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _stream(self, path, payload):
        conn, resp = _upstream(path, payload, stream=True)
        try:
            if resp.status != 200:
                resp.read()
                raise OSError(f"ollama returned {resp.status}")
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            sent = 0
            while True:
                line = resp.readline(MAX_REPLY)
                if not line:
                    break
                sent += len(line)
                if sent > MAX_REPLY:
                    break
                self.wfile.write(line)
                self.wfile.flush()
        finally:
            conn.close()

    def do_GET(self):
        path = self.path.rstrip("/")
        if path == "/health":
            return self._reply(200, {"status": "ok"})
        if path == "/status":
            return self._reply(200, {"ready": upstream_ready(), "model": MODEL})
        if path == "/api/tags":
            return self._reply(200, {"models": [{"name": MODEL, "model": MODEL}]})
        if path == "/api/version":
            try:
                conn = _connection()
                conn.request("GET", "/api/version")
                resp = conn.getresponse()
                data = json.loads(resp.read())
                _pool.put(conn)
                return self._reply(200, {"version": data.get("version", "")})
            except (OSError, http.client.HTTPException, ValueError):
                return self._reply(503, {"error": "The language model is not ready. Try again in a moment."})
        self._reply(404, {"error": "not found"})

    def do_POST(self):
        path = self.path.rstrip("/")
        if path not in ("/api/chat", "/api/generate", "/api/show"):
            return self._reply(404, {"error": "This practice server does not support that Ollama endpoint."})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= MAX_BODY:
                return self._reply(413, {"error": "The request is too large."})
            payload = json.loads(self.rfile.read(length))
            if path == "/api/show":
                return self._reply(200, show_model())
            request = clean_chat(payload) if path == "/api/chat" else clean_generate(payload)
        except (ValueError, TypeError) as exc:
            return self._reply(400, {"error": str(exc) or "Send valid JSON."})
        try:
            if request.get("stream"):
                return self._stream(path, request)
            reply = _upstream(path, request)
            shaped = chat_reply(reply) if path == "/api/chat" else generate_reply(reply)
            self._reply(200, shaped)
        except (OSError, http.client.HTTPException, ValueError, socket.timeout) as exc:
            print(f"ollama unavailable: {exc!r}", flush=True)
            self._reply(503, {"error": "The language model is not ready. Try again in a moment."})

    def log_message(self, fmt, *args):
        if "/health" not in self.path and "/status" not in self.path:
            super().log_message(fmt, *args)


if __name__ == "__main__":
    print(f"Ollama relay for {MODEL} listening on 8080", flush=True)
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
