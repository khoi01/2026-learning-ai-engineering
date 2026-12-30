"""Route learner Ollama calls to the relay, or to a practice model.

Learner code uses http://127.0.0.1:11434. When the relay is unreachable, a
practice model answers so the lessons still run. import ollama provides a
small stand-in for the Python SDK.
"""

import json
import os
import shlex
import sys
import types
from datetime import timedelta
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit

import requests
from requests.adapters import HTTPAdapter

HOSTS = {"127.0.0.1", "localhost", "0.0.0.0", "ollama", "host.docker.internal"}
PORT = 11434
MODEL = "qwen2.5:0.5b"
ALLOWED = {
    ("GET", "/api/tags"),
    ("GET", "/api/version"),
    ("POST", "/api/chat"),
    ("POST", "/api/generate"),
    ("POST", "/api/show"),
}

calls = []
_relay = os.environ.pop("OLLAMA_RELAY_URL", "")
_original_send = HTTPAdapter.send
_chat_count = 0
_pulled = {MODEL}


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


def _response(prepared, status, payload, content_type="application/json"):
    response = requests.Response()
    response.status_code = status
    response.reason = "OK" if status == 200 else "Error"
    if isinstance(payload, bytes):
        raw = payload
    elif isinstance(payload, str):
        raw = payload.encode()
    else:
        raw = json.dumps(payload).encode()
    response._content = raw
    response.raw = BytesIO(raw)
    response.encoding = "utf-8"
    response.headers["Content-Type"] = content_type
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
    if not messages and isinstance(body.get("prompt"), str):
        messages = [{"role": "user", "content": body["prompt"]}]
        if isinstance(body.get("system"), str):
            messages.insert(0, {"role": "system", "content": body["system"]})
    options = body.get("options") if isinstance(body.get("options"), dict) else {}
    system = " ".join(_text_of(messages, "system"))
    users = _text_of(messages, "user")
    assistants = _text_of(messages, "assistant")
    tools_used = _text_of(messages, "tool")
    last = users[-1] if users else ""
    low = last.lower()
    sys_low = system.lower()

    if tools_used:
        text = f"The lookup says {tools_used[-1]}."
    elif body.get("tools") and messages and messages[-1].get("role") == "user":
        return None  # Signal a tool call instead of a text reply.
    elif body.get("format"):
        if "city" in low or "place" in low or "town" in low or "cafe" in low:
            text = '{"city": "Ipoh", "country": "Malaysia"}'
        else:
            text = '{"topic": "tokens", "summary": "Models read text as tokens."}'
    elif "copy the matching procedure from the context" in sys_low:
        context = last.lower()
        question = low
        if "context:" in question:
            question = question.split("question:", 1)[-1]
        if ("aduan" in question or "complaint" in question) and (
            "complaint" in context or "online form" in context
        ):
            text = "Submit a complaint with the online form."
        elif ("password" in question or "laluan" in question) and "password" in context:
            text = "Reset a password from the account page."
        else:
            text = "I don't know."
    elif "answer only from the context" in sys_low:
        context = last.lower()
        question = low
        if "context:" in question:
            question = question.split("question:", 1)[-1]
        if "capital of france" in question or "atlantis" in question:
            text = "I don't know."
        elif ("aduan" in question or "complaint" in question) and (
            "complaint" in context or "online form" in context
        ):
            text = "Submit a complaint with the online form."
        elif ("password" in question or "laluan" in question) and "password" in context:
            text = "Reset a password from the account page."
        else:
            text = "I don't know."
    elif "rewrite the search query" in sys_low:
        if "password" in low or "laluan" in low:
            text = "How do I reset a password?"
        elif "err-42" in low or "printer" in low:
            text = "What does error ERR-42 mean?"
        else:
            text = "How do I submit a complaint?"
    elif "three alternative search queries" in sys_low:
        text = (
            "How do I submit a complaint?\n"
            "Where is the complaint form?\n"
            "How can I file an online complaint?"
        )
    elif "split the question into sub-questions" in sys_low:
        text = "How do I submit a complaint?\nHow do I reset a password?"
    elif "step-back question" in sys_low:
        text = "What are the complaint submission rules?"
    elif "hypothetical document" in sys_low:
        if "password" in low or "laluan" in low:
            text = "Reset a password from the account page."
        elif "err-42" in low or "printer" in low:
            text = "Error ERR-42 means the printer is offline."
        else:
            text = "Submit a complaint with the online form."
    elif "standalone search question" in sys_low:
        if "password" in low or "that" in low or "it" in low:
            text = "How do I reset a password?"
        else:
            text = last.strip() or "How do I submit a complaint?"
    elif "only the notes" in sys_low or "only use the notes" in sys_low:
        if "atlantis" in low:
            text = "I don't know from the notes."
        elif "george town" in sys_low and ("capital" in low or "penang" in low):
            text = "George Town"
        elif "open" in low and "9" in system:
            text = "The shop opens at 9."
        else:
            text = "I don't know from the notes."
    elif assistants and ("and on sunday" in low or "what about sunday" in low):
        text = "On Sunday we open at 10."
    elif "cafe assistant" in sys_low or "concise" in sys_low:
        text = "We open at 9."
    elif assistants:
        shown = " ".join(assistants).lower()
        if "positive" in shown or "negative" in shown:
            good = any(word in low for word in ("great", "love", "good", "excellent", "wonderful"))
            text = "positive" if good else "negative"
        else:
            text = "I remember the earlier turn."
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
    elif "capital of france" in low:
        text = "Paris"
    elif "2 + 2" in low or "2+2" in low:
        text = "4"
    elif "hello" in low or "say hi" in low:
        text = "Hello! How can I help you today?"
    elif "artificial intelligence" in low:
        text = "Artificial intelligence is software that performs tasks that usually need human judgment."
    elif "what is langgraph" in low:
        text = "LangGraph runs a stateful graph of nodes."
    elif "order" in low and "a17" in low:
        text = "Order A17 is ready."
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


def _tool_name(entry):
    if not isinstance(entry, dict):
        return ""
    function = entry.get("function") if isinstance(entry.get("function"), dict) else entry
    return str(function.get("name") or "")


def _tool_call(body):
    names = [_tool_name(item) for item in (body.get("tools") or [])]
    names = [name for name in names if name]
    messages = body.get("messages") if isinstance(body.get("messages"), list) else []
    users = _text_of(messages, "user")
    low = (users[-1] if users else "").lower()
    chosen = names[0] if names else "lookup_price"
    arguments = {}
    if "lookup_price" in names and ("price" in low or "tea" in low or not low):
        chosen, arguments = "lookup_price", {"item": "tea"}
    elif "lookup_order" in names:
        chosen, arguments = "lookup_order", {"order_id": "A17"}
    elif "fetch_post" in names:
        chosen, arguments = "fetch_post", {"post_id": 1}
    elif "retrieve_docs" in names:
        chosen, arguments = "retrieve_docs", {"query": users[-1] if users else "password"}
    elif "lookup_price" in names:
        chosen, arguments = "lookup_price", {"item": "tea"}
    return [{
        "function": {
            "name": chosen,
            "arguments": arguments,
        }
    }]


def _chat_payload(body):
    text = practice_reply(body)
    message = {"role": "assistant", "content": text or ""}
    if text is None:
        message = {"role": "assistant", "content": "", "tool_calls": _tool_call(body)}
        text = ""
    payload = {
        "model": MODEL,
        "message": message,
        "done": True,
        "done_reason": "stop",
        "prompt_eval_count": 8,
        "eval_count": max(1, len(text.split())),
        "eval_duration": 500_000_000,
        "total_duration": 600_000_000,
    }
    return payload, text


def _ndjson_chat(payload, text):
    if payload["message"].get("tool_calls"):
        lines = [payload]
    else:
        words = text.split() or [text]
        lines = []
        for index, word in enumerate(words, start=1):
            piece = word if index == len(words) else word + " "
            lines.append({
                "model": MODEL,
                "message": {"role": "assistant", "content": piece},
                "done": False,
            })
        lines.append({**payload, "message": {"role": "assistant", "content": ""}})
    return "".join(json.dumps(line) + "\n" for line in lines)


def _ndjson_generate(text, payload):
    words = text.split() or [text]
    lines = []
    for index, word in enumerate(words, start=1):
        piece = word if index == len(words) else word + " "
        lines.append({"model": MODEL, "response": piece, "done": False})
    lines.append({**payload, "response": ""})
    return "".join(json.dumps(line) + "\n" for line in lines)


def _practice(prepared, url):
    path = url.path.rstrip("/")
    if prepared.method == "GET" and path == "/api/tags":
        models = [{"name": name, "model": name} for name in sorted(_pulled)]
        return _response(prepared, 200, {"models": models})
    if prepared.method == "GET" and path == "/api/version":
        return _response(prepared, 200, {"version": "practice"})
    if prepared.method == "POST" and path == "/api/show":
        return _response(prepared, 200, {
            "modelfile": f"FROM {MODEL}\n",
            "details": {"family": "qwen2", "parameter_size": "0.5B", "quantization_level": "Q4_K_M"},
        })
    if prepared.method == "POST" and path == "/api/chat":
        body = _decode(prepared.body)
        payload, text = _chat_payload(body)
        if body.get("stream"):
            return _response(prepared, 200, _ndjson_chat(payload, text), "application/x-ndjson")
        return _response(prepared, 200, payload)
    if prepared.method == "POST" and path == "/api/generate":
        body = _decode(prepared.body)
        text = practice_reply(body) or ""
        payload = {
            "model": MODEL,
            "response": text,
            "done": True,
            "done_reason": "stop",
            "prompt_eval_count": 8,
            "eval_count": max(1, len(text.split())),
            "eval_duration": 500_000_000,
            "total_duration": 600_000_000,
        }
        if body.get("stream"):
            return _response(prepared, 200, _ndjson_generate(text, payload), "application/x-ndjson")
        return _response(prepared, 200, payload)
    return _response(prepared, 404, {"error": "This practice server does not support that Ollama endpoint."})


def _live(adapter, prepared, url, kwargs):
    global _relay
    if not _relay:
        return None
    forwarded = prepared.copy()
    forwarded.url = _relay + url.path
    timeout = kwargs.get("timeout") or 90
    try:
        response = _original_send(adapter, forwarded, timeout=timeout)
        body = response.content
    except requests.ConnectTimeout:
        raise
    except requests.ConnectionError:
        _relay = ""
        return None
    # Keep the body readable for callers that use stream=True and iter_lines().
    response.raw = BytesIO(body)
    return response


def _send(self, prepared, **kwargs):
    url = urlsplit(prepared.url)
    if url.hostname not in HOSTS or url.port != PORT:
        return _original_send(self, prepared, **kwargs)
    path = url.path.rstrip("/")
    if (prepared.method, path) not in ALLOWED:
        response = _response(prepared, 404, {"error": "This practice server does not support that Ollama endpoint."})
        practice = True
    else:
        response = _live(self, prepared, url, kwargs)
        practice = response is None
        if practice:
            response = _practice(prepared, url)
    response.url = prepared.url
    response.request = prepared
    calls.append({
        "method": prepared.method,
        "path": path,
        "body": _decode(prepared.body),
        "timeout": kwargs.get("timeout"),
        "status": response.status_code,
        "practice": practice,
    })
    return response


HTTPAdapter.send = _send


class _Box(dict):
    def __getattr__(self, name):
        try:
            value = self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc
        return _Box(value) if isinstance(value, dict) else value


def _post(path, payload, stream):
    response = requests.post(f"http://127.0.0.1:{PORT}{path}", json=payload, timeout=60, stream=stream)
    response.raise_for_status()
    if not stream:
        return _Box(response.json())

    def lines():
        for line in response.iter_lines():
            if line:
                yield _Box(json.loads(line))
    return lines()


def _sdk_chat(model=MODEL, messages=None, stream=False, options=None, format=None, tools=None):
    payload = {"model": model, "messages": messages or [], "stream": stream}
    if options:
        payload["options"] = options
    if format:
        payload["format"] = format
    if tools:
        payload["tools"] = tools
    return _post("/api/chat", payload, stream)


def _sdk_generate(model=MODEL, prompt="", stream=False, options=None, system=None, format=None):
    payload = {"model": model, "prompt": prompt, "stream": stream}
    if options:
        payload["options"] = options
    if system:
        payload["system"] = system
    if format:
        payload["format"] = format
    return _post("/api/generate", payload, stream)


def _sdk_list():
    response = requests.get(f"http://127.0.0.1:{PORT}/api/tags", timeout=10)
    response.raise_for_status()
    return _Box(response.json())


def _plain_messages(messages):
    plain = []
    for message in messages or []:
        if isinstance(message, dict):
            plain.append(dict(message))
        else:
            item = {"role": getattr(message, "role", "user"), "content": getattr(message, "content", "") or ""}
            plain.append(item)
    return plain


class Client:
    """Small Ollama client that sends requests through the lesson helper."""

    def __init__(self, host=None, **kwargs):
        self.host = host or f"http://127.0.0.1:{PORT}"

    def list(self):
        return _sdk_list()

    def chat(self, model=MODEL, messages=None, stream=False, tools=None, format=None, options=None, **kwargs):
        if options is not None and not isinstance(options, dict):
            options = dict(options)
        return _sdk_chat(
            model=model or MODEL,
            messages=_plain_messages(messages),
            stream=stream,
            options=options,
            format=format,
            tools=tools,
        )

    def generate(self, model=MODEL, prompt="", stream=False, options=None, system=None, format=None, **kwargs):
        if options is not None and not isinstance(options, dict):
            options = dict(options)
        return _sdk_generate(model=model or MODEL, prompt=prompt, stream=stream, options=options, system=system, format=format)

    def close(self):
        return None


class AsyncClient:
    def __init__(self, host=None, **kwargs):
        self._sync = Client(host=host, **kwargs)

    async def list(self):
        return self._sync.list()

    async def chat(self, *args, **kwargs):
        result = self._sync.chat(*args, **kwargs)
        if kwargs.get("stream"):
            async def lines():
                for item in result:
                    yield item
            return lines()
        return result

    async def close(self):
        return None


sdk = types.ModuleType("ollama")
sdk.chat = _sdk_chat
sdk.generate = _sdk_generate
sdk.list = _sdk_list
sdk.Client = Client
sdk.AsyncClient = AsyncClient
sdk.Message = dict
sdk.Options = dict


class ResponseError(Exception):
    def __init__(self, error, status_code=-1):
        super().__init__(error)
        self.error = error
        self.status_code = status_code


sdk.ResponseError = ResponseError
sys.modules["ollama"] = sdk


class CliError(Exception):
    pass


def run_cli(text):
    """Run a small practice version of the Ollama command line."""
    output = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        output.append("$ " + line)
        try:
            parts = shlex.split(line)
        except ValueError as exc:
            raise CliError(str(exc)) from exc
        if not parts or parts[0] != "ollama":
            raise CliError("Start each command with ollama.")
        args = parts[1:]
        if args == ["--version"]:
            output.append("ollama version practice")
        elif args == ["list"]:
            output.append("NAME              ID")
            for name in sorted(_pulled):
                output.append(f"{name}    local")
        elif len(args) == 2 and args[0] == "pull":
            if args[1] != MODEL:
                raise CliError(f"This practice server only downloads {MODEL}.")
            _pulled.add(args[1])
            output.append(f"pulled {args[1]}")
        elif len(args) == 2 and args[0] == "show":
            if args[1] not in _pulled:
                raise CliError(f"Pull {args[1]} before showing it.")
            output.append(f"Model: {args[1]}")
            output.append("Family: qwen2")
            output.append("Parameters: 0.5B")
        elif len(args) >= 3 and args[0] == "run":
            if args[1] not in _pulled:
                raise CliError(f"Pull {args[1]} before running it.")
            prompt = " ".join(args[2:])
            output.append(practice_reply({"prompt": prompt}) or "")
        else:
            raise CliError("Try ollama --version, list, pull, show or run.")
    return "\n".join(output) + ("\n" if output else "")


def preview_cli(path="commands.txt"):
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        return
    try:
        sys.stdout.write(run_cli(Path(path).read_text(encoding="utf-8")))
    except CliError as exc:
        sys.stderr.write(f"{path}: {exc}\n")
        raise SystemExit(1)


def read_modelfile(path="Modelfile"):
    found = {}
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2 or parts[0] not in {"FROM", "SYSTEM", "PARAMETER"}:
            raise SystemExit(f"{path}: line {number}: use FROM, SYSTEM or PARAMETER.")
        key, value = parts
        if key == "PARAMETER":
            bits = value.split(None, 1)
            if len(bits) != 2:
                raise SystemExit(f"{path}: line {number}: PARAMETER needs a name and a value.")
            found.setdefault("PARAMETER", {})[bits[0]] = bits[1]
        else:
            found[key] = value.strip().strip('"')
    if "FROM" not in found:
        raise SystemExit(f"{path}: start with FROM and a model name.")
    return found


def preview_modelfile(path="Modelfile"):
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        return
    info = read_modelfile(path)
    print("Base model:", info["FROM"])
    if "SYSTEM" in info:
        print("System:", info["SYSTEM"])
    for name, value in info.get("PARAMETER", {}).items():
        print(f"Parameter {name}: {value}")
