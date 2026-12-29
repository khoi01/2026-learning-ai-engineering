"""Read Dockerfile and Compose files without running Docker.

Running an edited file prints a short summary of what it describes.
Exercise checks reuse the same parsers.
"""

import json
import re
import shlex
import sys
from pathlib import Path

import yaml

INSTRUCTIONS = {
    "FROM", "RUN", "CMD", "LABEL", "MAINTAINER", "EXPOSE", "ENV", "ADD", "COPY",
    "ENTRYPOINT", "VOLUME", "USER", "WORKDIR", "ARG", "ONBUILD", "STOPSIGNAL",
    "HEALTHCHECK", "SHELL",
}
NEEDS_SOURCE = {"COPY", "ADD"}
CHECKING = len(sys.argv) > 1 and sys.argv[1] == "check"


class FileProblem(Exception):
    pass


def words(args):
    """Split instruction arguments written in shell or JSON form."""
    args = args.strip()
    if args.startswith("["):
        try:
            value = json.loads(args)
        except ValueError:
            raise FileProblem(f"{args} is not a valid JSON list. Use double quotes around each item.")
        if not all(isinstance(v, str) for v in value):
            raise FileProblem(f"Every item in {args} must be a quoted string.")
        return value
    try:
        return shlex.split(args)
    except ValueError as exc:
        raise FileProblem(f"Could not read '{args}': {exc}.")


def read_dockerfile(path="Dockerfile"):
    """Return [(INSTRUCTION, arguments), ...] with comments and continuations resolved."""
    steps, pending, start = [], "", 0
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not pending:
            start = number
        if line.endswith("\\"):
            pending += line[:-1] + " "
            continue
        full, pending = (pending + line).strip(), ""
        name, _, args = full.partition(" ")
        name, args = name.upper(), args.strip()
        if name not in INSTRUCTIONS:
            raise FileProblem(f"Line {start}: '{name}' is not a Dockerfile instruction.")
        if not args:
            raise FileProblem(f"Line {start}: {name} needs an argument.")
        if name in ("CMD", "ENTRYPOINT", "RUN", "COPY", "ADD"):
            parts = words(args)
            if name in NEEDS_SOURCE and len([p for p in parts if not p.startswith("--")]) < 2:
                raise FileProblem(f"Line {start}: {name} needs a source and a destination.")
        if name not in ("FROM", "ARG") and not any(s == "FROM" for s, _ in steps):
            raise FileProblem(f"Line {start}: the file must start with FROM.")
        steps.append((name, args))
    if pending:
        raise FileProblem(f"Line {start}: the last line ends with \\ but nothing follows.")
    if not any(s == "FROM" for s, _ in steps):
        raise FileProblem("The Dockerfile needs a FROM instruction.")
    return steps


def read_compose(path="compose.yaml"):
    try:
        doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        where = f" near line {mark.line + 1}" if mark else ""
        raise FileProblem(f"This is not valid YAML{where}: {getattr(exc, 'problem', exc)}.")
    except RecursionError:
        raise FileProblem("The YAML is nested too deeply.")
    if not isinstance(doc, dict) or not isinstance(doc.get("services"), dict) or not doc["services"]:
        raise FileProblem("Add a top-level 'services:' section with at least one service.")
    for name, service in doc["services"].items():
        if not isinstance(service, dict):
            raise FileProblem(f"Service '{name}' has no settings. Indent its settings underneath it.")
        if "build" not in service and "image" not in service:
            raise FileProblem(f"Service '{name}' needs 'build' or 'image'.")
    return doc


def items(service, key):
    value = service.get(key) or []
    return value if isinstance(value, list) else [value]


def ports(service):
    """Return port mappings as 'host:container' strings."""
    found = []
    for entry in items(service, "ports"):
        if isinstance(entry, dict):
            entry = f"{entry.get('published')}:{entry.get('target')}"
        entry = re.sub(r"/tcp$", "", str(entry))
        found.append(":".join(entry.split(":")[-2:]))
    return found


def volumes(service):
    found = []
    for entry in items(service, "volumes"):
        if isinstance(entry, dict):
            entry = f"{entry.get('source')}:{entry.get('target')}"
        found.append(":".join(str(entry).split(":")[:2]))
    return found


def environment(service):
    value = service.get("environment") or {}
    if isinstance(value, list):
        value = dict((str(v).split("=", 1) + [""])[:2] for v in value)
    if not isinstance(value, dict):
        raise FileProblem("'environment' should be a mapping or a list.")
    return {str(k): "" if v is None else str(v) for k, v in value.items()}


def depends_on(service):
    value = service.get("depends_on") or []
    return [str(v) for v in value] if isinstance(value, (list, dict)) else [str(value)]


def build_context(service):
    value = service.get("build")
    if isinstance(value, dict):
        value = value.get("context", ".")
    return str(value).rstrip("/") if value is not None else None


def _show_dockerfile(path):
    for name, args in read_dockerfile(path):
        shown = " ".join(words(args)) if name in ("CMD", "ENTRYPOINT") else args
        meaning = {
            "FROM": "Base image", "WORKDIR": "Working folder", "COPY": "Copy", "ADD": "Add",
            "RUN": "Run while building", "ENV": "Set variable", "EXPOSE": "Expose port",
            "USER": "Run as user", "CMD": "Start command", "ENTRYPOINT": "Entrypoint",
        }.get(name, name)
        print(f"{meaning}: {shown}")


def _show_compose(path):
    doc = read_compose(path)
    for name, service in doc["services"].items():
        context = build_context(service)
        print(f"Service {name}: " + (f"built from {context}" if context else f"image {service.get('image')}"))
        for label, values in (
            ("ports", ports(service)),
            ("environment", [f"{k}={v}" for k, v in environment(service).items()]),
            ("volumes", volumes(service)),
            ("depends on", depends_on(service)),
        ):
            if values:
                print(f"  {label}: {', '.join(values)}")
    shared = doc.get("volumes")
    if isinstance(shared, dict) and shared:
        print("Named volumes: " + ", ".join(map(str, shared)))


def preview(path):
    if CHECKING:
        return
    try:
        (_show_dockerfile if path.endswith("Dockerfile") else _show_compose)(path)
    except FileProblem as exc:
        sys.stdout.flush()
        sys.stderr.write(f"{path}: {exc}\n")
        sys.exit(1)
