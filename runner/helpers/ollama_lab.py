"""Route learner chat requests to a local model, or to a practice model.

Learner code talks to http://127.0.0.1:11434, the usual Ollama address.
Calls go through the relay when it is reachable. Otherwise a small practice
model answers, so the lessons still run without downloading a real model.
"""

import json
import os
from datetime import timedelta
from urllib.parse import urlsplit

import requests
from requests.adapters import HTTPAdapter

HOSTS = {"127.0.0.1", "localhost", "0.0.0.0", "ollama", "host.docker.internal"}
PORT = 11434
MODEL = "qwen2.5:0.5b"

calls = []  # Every intercepted call, inspected by the exercise checker.
_relay = os.environ.pop("OLLAMA_RELAY_URL", "")
_original_send = HTTPAdapter.send
_chat_count = 0


def _decode(raw):
    if not raw:
        return {}
    if isinstance(raw, bytes):
        raw = raw.decode("utf-8", "replace")
    try:
        value = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    return value if isinstance(value, dict) else {}


def _response(prepared, status, payload):
    response = requests.Response()
    response.status_code = status
    response.reason = "OK" if status == 200 else "Error"
    response._content = json.dumps(payload).encode()
    response.encoding = "utf-8"
    response.headers["Content-Type"] = "application/json"
    response.elapsed = timedelta(0)
    response.url = prepared.url
    response.request = prepared
    return response


def _text_of(messages, role):
    return [m.get("content", "") for m in messages if isinstance(m, dict) and m.get("role") == role]


def practice_reply(body):
    """Return a short, stable reply for the prompts used in the lessons."""
    global _chat_count
    _chat_count += 1
    messages = body.get("messages") if isinstance(body.get("messages"), list) else []
    options = body.get("options") if isinstance(body.get("options"), dict) else {}
    system = " ".join(_text_of(messages, "system"))
    users = _text_of(messages, "user")
    assistants = _text_of(messages, "assistant")
    last = users[-1] if users else ""
    low = last.lower()
    sys_low = system.lower()

    if body.get("format"):
        if "city" in low or "place" in low or "town" in low:
            text = '{"city": "Ipoh", "country": "Malaysia"}'
        else:
            text = '{"topic": "tokens", "summary": "Models read text as tokens."}'
    elif "only the notes" in sys_low or "only use the notes" in sys_low:
        if "atlantis" in low or "atlantis" in sys_low and "capital" in low:
            text = "I don't know from the notes."
        elif "george town" in sys_low and ("capital" in low or "penang" in low):
            text = "George Town"
        elif "open" in low and "9" in system:
            text = "The shop opens at 9."
        else:
            text = "I don't know from the notes."
    elif assistants:
        shown = " ".join(assistants).lower()
        if "positive" in shown or "negative" in shown:
            good = any(word in low for word in ("great", "love", "good", "excellent", "wonderful"))
            text = "positive" if good else "negative"
        else:
            text = "positive" if "great" in low or "good" in low else "negative"
    elif "sentiment" in low or "review" in low:
        text = "positive" if any(word in low for word in ("great", "love", "good", "excellent")) else "negative"
    elif "one word" in sys_low or "one word" in low:
        text = "Python"
    elif "librarian" in sys_low:
        text = "The library opens at 9."
    elif "bullet" in sys_low or "bullet" in low:
        text = "- Read the question\n- Answer briefly\n- Stop"
    elif "large language model" in low or "what is an llm" in low:
        text = "A large language model predicts the next token in a sequence of text."
    elif "generative" in low:
        text = "Generative AI creates new text instead of only labelling existing text."
    elif "capital of france" in low:
        text = "Paris"
    elif "2 + 2" in low or "2+2" in low:
        text = "4"
    elif "hello" in low or "say hi" in low:
        text = "Hello! How can I help you today?"
    elif system:
        text = "Here is a short answer based on your instructions."
    else:
        text = "Here is a short practice answer."

    temperature = options.get("temperature", 0)
    try:
        temperature = float(temperature)
    except (TypeError, ValueError):
        temperature = 0
    if temperature > 0 and _chat_count > 1 and not body.get("format"):
        text = text + " The wording can change when temperature is above zero."
    return text


def _practice(prepared, url):
    if prepared.method == "GET" and url.path.rstrip("/") == "/api/tags":
        return _response(prepared, 200, {"models": [{"name": MODEL, "model": MODEL}]})
    if prepared.method == "POST" and url.path.rstrip("/") == "/api/chat":
        body = _decode(prepared.body)
        content = practice_reply(body)
        return _response(prepared, 200, {
            "model": MODEL,
            "message": {"role": "assistant", "content": content},
            "done": True,
            "done_reason": "stop",
            "prompt_eval_count": 8,
            "eval_count": max(1, len(content.split())),
        })
    return _response(prepared, 404, {"error": "This practice server supports GET /api/tags and POST /api/chat."})


def _live(adapter, prepared, url, kwargs):
    global _relay
    if not _relay:
        return None
    forwarded = prepared.copy()
    forwarded.url = _relay + url.path
    timeout = kwargs.get("timeout") or 90
    try:
        response = _original_send(adapter, forwarded, timeout=timeout)
        response.content
    except requests.ConnectTimeout:
        raise
    except requests.ConnectionError:
        _relay = ""
        return None
    return response


def _send(self, prepared, **kwargs):
    url = urlsplit(prepared.url)
    if url.hostname not in HOSTS or url.port != PORT:
        return _original_send(self, prepared, **kwargs)
    response = _live(self, prepared, url, kwargs)
    practice = response is None
    if practice:
        response = _practice(prepared, url)
    response.url = prepared.url
    response.request = prepared
    calls.append({
        "method": prepared.method,
        "path": url.path.rstrip("/"),
        "body": _decode(prepared.body),
        "timeout": kwargs.get("timeout"),
        "status": response.status_code,
        "practice": practice,
    })
    return response


HTTPAdapter.send = _send
