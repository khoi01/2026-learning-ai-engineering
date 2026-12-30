"""LangGraph helpers for Level 16.

Docker lessons use the real langgraph package. Host tests without that
package get a small stand-in with the same lesson APIs.
"""

from __future__ import annotations

import sys
import time
import types
from typing import Annotated, TypedDict, get_args, get_origin, get_type_hints


START = "__start__"
END = "__end__"


def add_messages(left, right):
    messages = list(left or [])
    incoming = right if isinstance(right, list) else [right]
    for item in incoming:
        messages.append(item)
    return messages


class MessagesState(TypedDict):
    messages: Annotated[list, add_messages]


class Interrupt:
    def __init__(self, value):
        self.value = value

    def __repr__(self):
        return f"Interrupt(value={self.value!r})"


class Command:
    def __init__(self, *, resume=None, update=None, goto=()):
        self.resume = resume
        self.update = update
        self.goto = goto


class RetryPolicy:
    def __init__(
        self,
        initial_interval=0.5,
        backoff_factor=2.0,
        max_interval=128.0,
        max_attempts=3,
        jitter=True,
        retry_on=None,
    ):
        self.initial_interval = initial_interval
        self.backoff_factor = backoff_factor
        self.max_interval = max_interval
        self.max_attempts = max_attempts
        self.jitter = jitter
        self.retry_on = retry_on or _default_retry_on


def _default_retry_on(exc):
    if isinstance(exc, ConnectionError):
        return True
    if isinstance(
        exc,
        (
            ValueError,
            TypeError,
            ArithmeticError,
            ImportError,
            LookupError,
            NameError,
            SyntaxError,
            RuntimeError,
            ReferenceError,
            StopIteration,
            OSError,
        ),
    ):
        return False
    return True


class MemorySaver:
    def __init__(self):
        self.store = {}


class _InterruptStop(Exception):
    def __init__(self, value):
        super().__init__(value)
        self.value = value


_RUNTIME = {"resume": None, "interrupted": False}


def interrupt(value):
    if _RUNTIME["resume"] is not None:
        resumed = _RUNTIME["resume"]
        _RUNTIME["resume"] = None
        return resumed
    raise _InterruptStop(value)


def tools_condition(state, messages_key="messages"):
    messages = state.get(messages_key) if isinstance(state, dict) else state[messages_key]
    last = messages[-1]
    calls = getattr(last, "tool_calls", None)
    if calls is None and isinstance(last, dict):
        calls = last.get("tool_calls")
    return "tools" if calls else END


class ToolNode:
    def __init__(self, tools, name="tools", **kwargs):
        self.tools = {}
        for item in tools:
            tool_name = getattr(item, "name", None) or getattr(item, "__name__", "tool")
            self.tools[tool_name] = item

    def __call__(self, state):
        from langchain_core.messages import ToolMessage

        messages = state["messages"] if isinstance(state, dict) else state.messages
        last = messages[-1]
        calls = getattr(last, "tool_calls", None)
        if calls is None and isinstance(last, dict):
            calls = last.get("tool_calls") or []
        output = []
        for call in calls or []:
            name = call.get("name")
            args = call.get("args") or {}
            tool = self.tools[name]
            result = tool.invoke(args) if hasattr(tool, "invoke") else tool(**args)
            output.append(ToolMessage(content=str(result), name=name, tool_call_id=str(call.get("id") or name)))
        return {"messages": output}


def _install_module(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    sys.modules[name] = module
    return module


def _schema_hints(schema):
    if schema is None:
        return {}
    try:
        return get_type_hints(schema, include_extras=True)
    except Exception:
        return dict(getattr(schema, "__annotations__", {}) or {})


def _reducer_for(hint):
    if get_origin(hint) is Annotated:
        extra = get_args(hint)[1:]
        for item in extra:
            if callable(item):
                return item
    return None


def _is_model(schema):
    return isinstance(schema, type) and hasattr(schema, "model_fields")


class StateGraph:
    def __init__(self, schema):
        self.schema = schema
        self.nodes = {}
        self.retry = {}
        self.edges = []
        self.conditional = {}

    def add_node(self, name, action=None, *, retry_policy=None, **kwargs):
        if action is None and not isinstance(name, str):
            action = name
            name = getattr(action, "__name__", "node")
        self.nodes[name] = action
        if retry_policy is not None:
            self.retry[name] = retry_policy
        return self

    def add_edge(self, start, end):
        self.edges.append((start, end))
        return self

    def add_conditional_edges(self, source, path, path_map=None):
        self.conditional[source] = (path, path_map)
        return self

    def compile(self, checkpointer=None, **kwargs):
        return CompiledStateGraph(self, checkpointer=checkpointer)


class _Snapshot:
    def __init__(self, values):
        self.values = values


class CompiledStateGraph:
    def __init__(self, builder, checkpointer=None):
        self.builder = builder
        self.checkpointer = checkpointer
        self.hints = _schema_hints(builder.schema)
        self.reducers = {key: _reducer_for(hint) for key, hint in self.hints.items()}

    def _thread(self, config):
        if not config:
            return None
        return (config.get("configurable") or {}).get("thread_id")

    def _load(self, config):
        thread = self._thread(config)
        if self.checkpointer is None or thread is None:
            return {}, None
        saved = self.checkpointer.store.get(thread) or {}
        return dict(saved.get("values") or {}), saved.get("interrupt")

    def _save(self, config, values, interrupt_value=None):
        thread = self._thread(config)
        if self.checkpointer is None or thread is None:
            return
        self.checkpointer.store[thread] = {
            "values": dict(values),
            "interrupt": interrupt_value,
        }

    def get_state(self, config):
        values, _ = self._load(config)
        return _Snapshot(values)

    def _coerce_in(self, state):
        if _is_model(self.builder.schema):
            return self.builder.schema(**state)
        return state

    def _as_dict(self, state):
        if hasattr(state, "model_dump"):
            return dict(state.model_dump())
        return dict(state)

    def _merge(self, state, update):
        if not update:
            return state
        merged = dict(state)
        for key, value in update.items():
            reducer = self.reducers.get(key)
            if reducer and key in merged:
                merged[key] = reducer(merged.get(key), value)
            else:
                merged[key] = value
        return merged

    def _successors(self, node, state):
        if node in self.builder.conditional:
            path, path_map = self.builder.conditional[node]
            chosen = path(self._coerce_in(state) if _is_model(self.builder.schema) else state)
            if path_map:
                chosen = path_map[chosen] if chosen in path_map else chosen
            return [chosen]
        return [end for start, end in self.builder.edges if start == node]

    def _call_node(self, name, state):
        action = self.builder.nodes[name]
        policy = self.builder.retry.get(name)
        attempts = policy.max_attempts if policy else 1
        last_error = None
        for attempt in range(1, attempts + 1):
            try:
                payload = self._coerce_in(state)
                if hasattr(action, "invoke") and action.__class__.__name__ == "CompiledStateGraph":
                    result = action.invoke(self._as_dict(state))
                else:
                    result = action(payload)
                if isinstance(result, Command):
                    return result
                if hasattr(result, "model_dump"):
                    result = result.model_dump()
                return result or {}
            except _InterruptStop:
                raise
            except Exception as exc:
                last_error = exc
                retry = policy and attempt < attempts and policy.retry_on(exc)
                if not retry:
                    raise
                time.sleep(0)
        raise last_error

    def _run(self, state, resume=None):
        _RUNTIME["resume"] = resume
        current = [START]
        seen_interrupt = None
        updates_log = []
        safety = 0
        finished = set()
        while current and safety < 50:
            safety += 1
            ready = []
            for node in current:
                if node == END:
                    continue
                if node == START:
                    ready.extend(self._successors(START, state))
                    continue
                ready.append(node)
            # Unique, stable order
            ordered = []
            for node in ready:
                if node not in ordered and node != END:
                    ordered.append(node)
            if not ordered:
                break
            next_nodes = []
            pending_updates = []
            for node in ordered:
                try:
                    update = self._call_node(node, state)
                except _InterruptStop as stop:
                    seen_interrupt = stop.value
                    return state, seen_interrupt, updates_log, node
                goto = None
                if isinstance(update, Command):
                    goto = update.goto
                    update = update.update or {}
                pending_updates.append((node, update, goto))
                updates_log.append({node: update})
                finished.add(node)
            for node, update, _goto in pending_updates:
                state = self._merge(state, update)
            for node, _update, goto in pending_updates:
                if goto:
                    targets = [goto] if isinstance(goto, str) else list(goto)
                    next_nodes.extend(targets)
                else:
                    next_nodes.extend(self._successors(node, state))
            current = next_nodes
        return state, seen_interrupt, updates_log, None

    def invoke(self, input, config=None):
        resume = None
        payload = input
        if isinstance(input, Command):
            resume = input.resume
            payload = input.update or {}
        saved, pending = self._load(config)
        state = dict(saved)
        if isinstance(payload, dict):
            state = self._merge(state, payload)
        if pending is not None and resume is None:
            result = dict(state)
            result["__interrupt__"] = [Interrupt(pending)]
            return result
        state, interrupt_value, _updates, _node = self._run(state, resume=resume)
        self._save(config, state, interrupt_value)
        result = dict(state)
        if interrupt_value is not None:
            result["__interrupt__"] = [Interrupt(interrupt_value)]
        return result

    def stream(self, input, config=None, stream_mode="updates"):
        result_holder = {}

        saved, _pending = self._load(config)
        state = dict(saved)
        if isinstance(input, dict):
            state = self._merge(state, input)
        state, interrupt_value, updates, _node = self._run(state)
        self._save(config, state, interrupt_value)
        if stream_mode == "values":
            yield dict(input or {})
            yield dict(state)
            return
        for item in updates:
            yield item


def _ensure_packages():
    try:
        import langgraph  # noqa: F401
        return
    except Exception:
        pass

    graph = _install_module(
        "langgraph.graph",
        StateGraph=StateGraph,
        START=START,
        END=END,
        MessagesState=MessagesState,
        add_messages=add_messages,
    )
    memory = _install_module("langgraph.checkpoint.memory", MemorySaver=MemorySaver, InMemorySaver=MemorySaver)
    checkpoint = _install_module("langgraph.checkpoint", memory=memory)
    types_mod = _install_module(
        "langgraph.types",
        interrupt=interrupt,
        Command=Command,
        RetryPolicy=RetryPolicy,
        Interrupt=Interrupt,
    )
    prebuilt = _install_module(
        "langgraph.prebuilt",
        ToolNode=ToolNode,
        tools_condition=tools_condition,
    )
    root = _install_module(
        "langgraph",
        graph=graph,
        types=types_mod,
        checkpoint=checkpoint,
        prebuilt=prebuilt,
    )
    sys.modules["langgraph.graph"] = graph
    sys.modules["langgraph.checkpoint"] = checkpoint
    sys.modules["langgraph.checkpoint.memory"] = memory
    sys.modules["langgraph.types"] = types_mod
    sys.modules["langgraph.prebuilt"] = prebuilt
    return root


_ensure_packages()
