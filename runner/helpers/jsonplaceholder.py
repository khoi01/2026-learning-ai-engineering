"""Route `requests` calls for JSONPlaceholder out of the sandbox.

Calls to https://jsonplaceholder.typicode.com go through the relay service.
When the relay is absent or the internet is unreachable, a bundled copy of
the data answers instead.
"""

import json
import os
import re
from datetime import timedelta
from http import HTTPStatus
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import requests
from requests.adapters import HTTPAdapter

HOST = "jsonplaceholder.typicode.com"
NESTED = {"posts", "albums", "todos"}

data = json.loads(Path(__file__).with_name("jsonplaceholder_data.json").read_text(encoding="utf-8"))
calls = []  # Every call made, inspected by the exercise checker.
_relay = os.environ.pop("API_RELAY_URL", "")
_original_send = HTTPAdapter.send


def _text(value):
    return str(value).lower() if isinstance(value, bool) else str(value)


def _mirror(method, path, query, body):
    """Imitate JSONPlaceholder, which accepts writes but never stores them."""
    match = re.fullmatch(r"/(\w+)(?:/(\d+))?(?:/(\w+))?/?", path)
    if not match or match.group(1) not in data:
        return 404, {}
    name, item_id, child = match.groups()
    items = data[name]
    item = next((i for i in items if item_id and i["id"] == int(item_id)), None)

    if child:
        if method == "GET" and name == "users" and child in NESTED:
            return 200, [i for i in data[child] if i["userId"] == int(item_id)]
        return 404, {}
    if method == "GET":
        if item_id:
            return (200, item) if item else (404, {})
        filters = parse_qs(query)
        limit = filters.pop("_limit", [""])[0]
        found = [i for i in items if all(_text(i.get(k)) in v for k, v in filters.items())]
        return 200, found[:int(limit)] if limit.isdigit() else found
    if method == "POST" and not item_id:
        return 201, {**body, "id": len(items) + 1}
    if method == "DELETE":
        return 200, {}
    if method in ("PUT", "PATCH") and item:
        base = item if method == "PATCH" else {}
        return 200, {**base, **body, "id": item["id"]}
    return 404, {}


def _decode(raw):
    if not raw:
        return {}
    try:
        value = json.loads(raw)
        return value if isinstance(value, dict) else {}
    except (ValueError, TypeError):
        raw = raw.decode() if isinstance(raw, bytes) else str(raw)
        return {k: v[0] for k, v in parse_qs(raw).items()}


def _offline_response(prepared, url):
    status, payload = _mirror(prepared.method, url.path, url.query, _decode(prepared.body))
    response = requests.Response()
    response.status_code = status
    response.reason = HTTPStatus(status).phrase
    response._content = json.dumps(payload).encode()
    response.encoding = "utf-8"
    response.headers["Content-Type"] = "application/json; charset=utf-8"
    response.elapsed = timedelta(0)
    return response


def _live_response(adapter, prepared, url, kwargs):
    global _relay
    if not _relay:
        return None
    forwarded = prepared.copy()
    forwarded.url = _relay + url.path + (f"?{url.query}" if url.query else "")
    try:
        response = _original_send(adapter, forwarded, timeout=kwargs.get("timeout"))
        response.content  # Read the body now so the connection is released.
    except requests.ConnectTimeout:
        raise
    except requests.ConnectionError:
        _relay = ""
        return None
    if response.headers.get("X-Relay-Offline"):
        _relay = ""
        return None
    return response


def _send(self, prepared, **kwargs):
    url = urlsplit(prepared.url)
    if url.hostname != HOST:
        return _original_send(self, prepared, **kwargs)
    response = _live_response(self, prepared, url, kwargs)
    if response is None:
        response = _offline_response(prepared, url)
    response.url = prepared.url
    response.request = prepared
    calls.append({
        "method": prepared.method, "path": url.path.rstrip("/"), "query": url.query,
        "body": _decode(prepared.body), "timeout": kwargs.get("timeout"),
        "status": response.status_code,
    })
    return response


HTTPAdapter.send = _send
