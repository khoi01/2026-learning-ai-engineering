"""Load lesson content from YAML files into SQLite."""

import json
import re
from pathlib import Path

import yaml

from .checker import CONSTRUCTS

FILE_RE = re.compile(
    r"^(\w[\w-]*/)*(\.env|\.env\.example|\.gitignore|Dockerfile|Modelfile|[\w-][\w.-]*\.(py|txt|csv|json|log|md|sql|cfg|html|yaml))$")
# Modules in runner/helpers, loaded before main.py runs.
HELPERS = {"jsonplaceholder", "flask_lab", "containers", "git_lab", "ollama_lab", "embed_lab", "vector_lab", "rag_lab", "adv_rag_lab", "graph_lab"}

REQUIRED = (
    "slug", "number", "title", "summary", "explanation", "technical",
    "real_world", "example_code", "expected_output", "exercise",
)
REQUIRED_EXERCISE = ("instructions", "solution", "tests")


def load_content(content_dir):
    """Return parsed level documents, validating required fields."""
    files = sorted(Path(content_dir).glob("*.yaml"))
    if not files:
        raise RuntimeError(f"No content files found in {content_dir}")
    levels, slugs = [], set()
    for path in files:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        level = doc["level"]
        for lesson in doc["tutorials"]:
            missing = [k for k in REQUIRED if k not in lesson]
            if missing:
                raise ValueError(f"{path.name}: {lesson.get('slug', '?')} is missing {missing}")
            missing = [k for k in REQUIRED_EXERCISE if k not in lesson["exercise"]]
            if missing:
                raise ValueError(f"{path.name}: exercise for {lesson['slug']} is missing {missing}")
            unknown = set(lesson["exercise"].get("requires", [])) - CONSTRUCTS.keys()
            if unknown:
                raise ValueError(f"{lesson['slug']}: unknown requires {sorted(unknown)}")
            unknown = set(lesson.get("helpers", [])) - HELPERS
            if unknown:
                raise ValueError(f"{lesson['slug']}: unknown helpers {sorted(unknown)}")
            test_files = [n for t in lesson["exercise"]["tests"] for n in t.get("files", {})]
            for edit in (lesson.get("example_edit"), lesson["exercise"].get("edit")):
                if edit:
                    if not str(edit.get("driver", "")).strip() or "file" not in edit:
                        raise ValueError(f"{lesson['slug']}: an editable file needs 'file' and 'driver'")
                    test_files.append(edit["file"])
            for name in [*lesson.get("example_files", {}), *lesson["exercise"].get("files", {}), *test_files]:
                if not FILE_RE.match(name) or name == "main.py":
                    raise ValueError(f"{lesson['slug']}: invalid supporting file {name}")
            if lesson["slug"] in slugs:
                raise ValueError(f"Duplicate slug: {lesson['slug']}")
            slugs.add(lesson["slug"])
        levels.append((level, doc["tutorials"]))
    return levels


def seed(conn, content_dir):
    """Insert or update lessons by slug. User progress is left untouched."""
    seen = []
    with conn:
        for level, lessons in load_content(content_dir):
            conn.execute(
                """INSERT INTO levels (number, title, description) VALUES (?, ?, ?)
                   ON CONFLICT (number) DO UPDATE SET
                   title = excluded.title, description = excluded.description""",
                (level["number"], level["title"], level.get("description", "").strip()),
            )
            level_id = conn.execute(
                "SELECT id FROM levels WHERE number = ?", (level["number"],)
            ).fetchone()[0]

            for lesson in lessons:
                values = {
                    "level_id": level_id,
                    "slug": lesson["slug"],
                    "number": lesson["number"],
                    "title": lesson["title"],
                    "summary": lesson["summary"].strip(),
                    "minutes": lesson.get("minutes", 15),
                    "explanation": lesson["explanation"],
                    "technical": lesson["technical"],
                    "real_world": lesson["real_world"],
                    "example_code": lesson["example_code"],
                    "example_stdin": lesson.get("example_stdin", ""),
                    "expected_output": lesson["expected_output"],
                    "expected_pattern": lesson.get("expected_pattern"),
                    "example_files": json.dumps(lesson.get("example_files", {})),
                    "helpers": json.dumps(lesson.get("helpers", [])),
                    "example_edit": json.dumps(lesson.get("example_edit")),
                    "exercise": json.dumps({**lesson["exercise"], "helpers": lesson.get("helpers", [])}),
                    "active": 1,
                }
                columns = ", ".join(values)
                marks = ", ".join("?" for _ in values)
                updates = ", ".join(f"{k} = excluded.{k}" for k in values if k != "slug")
                conn.execute(
                    f"INSERT INTO tutorials ({columns}) VALUES ({marks}) "
                    f"ON CONFLICT (slug) DO UPDATE SET {updates}",
                    tuple(values.values()),
                )
                seen.append(lesson["slug"])

        # Hide lessons removed from the content files but keep their progress.
        marks = ", ".join("?" for _ in seen)
        conn.execute(f"UPDATE tutorials SET active = 0 WHERE slug NOT IN ({marks})", seen)
