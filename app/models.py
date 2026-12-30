"""SQLite storage for users, lessons and per-user progress."""

import json
import sqlite3
from datetime import datetime, timezone

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS levels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number INTEGER NOT NULL UNIQUE,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS tutorials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level_id INTEGER NOT NULL REFERENCES levels(id) ON DELETE CASCADE,
    slug TEXT NOT NULL UNIQUE,
    number INTEGER NOT NULL,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    minutes INTEGER NOT NULL DEFAULT 15,
    explanation TEXT NOT NULL,
    technical TEXT NOT NULL,
    real_world TEXT NOT NULL,
    example_code TEXT NOT NULL,
    example_stdin TEXT NOT NULL DEFAULT '',
    expected_output TEXT NOT NULL,
    expected_pattern TEXT,
    example_files TEXT NOT NULL DEFAULT '{}',
    helpers TEXT NOT NULL DEFAULT '[]',
    example_edit TEXT NOT NULL DEFAULT 'null',
    exercise TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS tutorial_progress (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tutorial_id INTEGER NOT NULL REFERENCES tutorials(id) ON DELETE CASCADE,
    is_completed INTEGER NOT NULL DEFAULT 0,
    completed_at TEXT,
    exercise_passed INTEGER NOT NULL DEFAULT 0,
    saved_code TEXT,
    saved_exercise_code TEXT,
    notes TEXT NOT NULL DEFAULT '',
    last_visited_at TEXT,
    updated_at TEXT,
    PRIMARY KEY (user_id, tutorial_id)
);

CREATE TABLE IF NOT EXISTS sheet_sync (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    queued_at TEXT NOT NULL,
    last_error TEXT NOT NULL DEFAULT ''
);
"""

PROGRESS_COLUMNS = """
    COALESCE(p.is_completed, 0) AS is_completed,
    p.completed_at,
    COALESCE(p.exercise_passed, 0) AS exercise_passed,
    p.saved_code,
    p.saved_exercise_code,
    COALESCE(p.notes, '') AS notes,
    p.last_visited_at
"""

DRAFT_FIELDS = ("saved_code", "saved_exercise_code", "notes")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def connect(path):
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn):
    conn.execute("PRAGMA journal_mode = WAL")
    conn.executescript(SCHEMA)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(tutorials)")}
    added = {"example_files": "'{}'", "helpers": "'[]'", "example_edit": "'null'"}
    for name, default in added.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE tutorials ADD COLUMN {name} TEXT NOT NULL DEFAULT {default}")
    user_columns = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
    if "role" not in user_columns:
        conn.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
    conn.commit()


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


# Users

def create_user(username, password_hash, role="user"):
    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, now()),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return None
    return cur.lastrowid


def get_user(user_id):
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_user_by_name(username):
    return get_db().execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def list_users():
    return get_db().execute(
        "SELECT id, username, role, created_at FROM users ORDER BY username COLLATE NOCASE"
    ).fetchall()


def promote_admin(username):
    name = (username or "").strip()
    if not name:
        return
    db = get_db()
    db.execute("UPDATE users SET role = 'admin' WHERE username = ?", (name,))
    db.commit()


def queue_sync(user_id):
    db = get_db()
    db.execute(
        "INSERT INTO sheet_sync (user_id, queued_at, last_error) VALUES (?, ?, '') "
        "ON CONFLICT (user_id) DO UPDATE SET queued_at = excluded.queued_at",
        (user_id, now()),
    )
    db.commit()


def pending_sync_ids(conn=None):
    db = conn or get_db()
    return [row["user_id"] for row in db.execute("SELECT user_id FROM sheet_sync ORDER BY queued_at")]


def clear_sync(user_id, conn=None):
    db = conn or get_db()
    db.execute("DELETE FROM sheet_sync WHERE user_id = ?", (user_id,))
    db.commit()


def mark_sync_error(user_id, message, conn=None):
    db = conn or get_db()
    db.execute("UPDATE sheet_sync SET last_error = ? WHERE user_id = ?", (message[:300], user_id))
    db.commit()


def sheet_payload(user_id, conn=None):
    db = conn or get_db()
    user = db.execute("SELECT id, username, role, created_at FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        return None
    lessons = db.execute(
        """
        SELECT t.title, t.slug, t.number,
               COALESCE(p.is_completed, 0) AS is_completed,
               p.completed_at,
               COALESCE(p.exercise_passed, 0) AS exercise_passed,
               p.last_visited_at
        FROM tutorials t
        LEFT JOIN tutorial_progress p ON p.tutorial_id = t.id AND p.user_id = ?
        WHERE t.active = 1
        ORDER BY t.number
        """,
        (user_id,),
    ).fetchall()
    total = len(lessons)
    completed = sum(row["is_completed"] for row in lessons)
    exercises = sum(row["exercise_passed"] for row in lessons)
    visited = [row for row in lessons if row["last_visited_at"]]
    last_activity = max((row["last_visited_at"] for row in visited), default=user["created_at"])
    current = next((row for row in lessons if row["last_visited_at"] and not row["is_completed"]), None)
    if current is None:
        current = next((row for row in lessons if not row["is_completed"]), None)
    stamp = now()
    return {
        "user": {
            "username": user["username"],
            "role": user["role"] or "user",
            "last_activity": last_activity,
            "updated_at": stamp,
        },
        "progress": {
            "username": user["username"],
            "completed": completed,
            "total": total,
            "exercises_passed": exercises,
            "percent": _percent(completed, total),
            "current_lesson": current["title"] if current else "Finished",
            "last_activity": last_activity,
            "updated_at": stamp,
        },
        "lessons": [
            {
                "username": user["username"],
                "slug": row["slug"],
                "is_completed": int(row["is_completed"]),
                "completed_at": row["completed_at"] or "",
                "exercise_passed": int(row["exercise_passed"]),
                "last_visited_at": row["last_visited_at"] or "",
            }
            for row in lessons
            if row["is_completed"] or row["exercise_passed"] or row["last_visited_at"]
        ],
    }


def _flag(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    return str(value or "").strip().lower() in {"1", "true", "yes"}


def _stamp(value):
    text = str(value or "").strip()
    return text or None


def _later(left, right):
    if not left:
        return right
    if not right:
        return left
    return left if left >= right else right


def apply_remote_progress(user_id, lessons):
    """Merge sheet lesson rows into local progress. Completed work stays completed."""
    db = get_db()
    by_slug = {
        row["slug"]: row["id"]
        for row in db.execute("SELECT id, slug FROM tutorials WHERE active = 1")
    }
    changed = False
    for item in lessons or []:
        slug = str(item.get("slug") or "").strip()
        tutorial_id = by_slug.get(slug)
        if tutorial_id is None:
            continue
        local = db.execute(
            """
            SELECT is_completed, completed_at, exercise_passed, last_visited_at
            FROM tutorial_progress WHERE user_id = ? AND tutorial_id = ?
            """,
            (user_id, tutorial_id),
        ).fetchone()
        remote_completed = _flag(item.get("is_completed"))
        remote_passed = _flag(item.get("exercise_passed"))
        remote_visited = _stamp(item.get("last_visited_at"))
        remote_completed_at = _stamp(item.get("completed_at"))
        if local is None:
            if not (remote_completed or remote_passed or remote_visited):
                continue
            _update_progress(
                user_id,
                tutorial_id,
                is_completed=int(remote_completed),
                completed_at=remote_completed_at if remote_completed else None,
                exercise_passed=int(remote_passed),
                last_visited_at=remote_visited,
            )
            changed = True
            continue
        completed = bool(local["is_completed"]) or remote_completed
        passed = bool(local["exercise_passed"]) or remote_passed
        visited = _later(local["last_visited_at"], remote_visited)
        completed_at = local["completed_at"] or (remote_completed_at if completed else None)
        if (
            completed != bool(local["is_completed"])
            or passed != bool(local["exercise_passed"])
            or visited != local["last_visited_at"]
            or completed_at != local["completed_at"]
        ):
            _update_progress(
                user_id,
                tutorial_id,
                is_completed=int(completed),
                completed_at=completed_at,
                exercise_passed=int(passed),
                last_visited_at=visited,
            )
            changed = True
    return changed


# Lessons and progress

def _lesson(row):
    lesson = dict(row)
    lesson["is_completed"] = bool(lesson["is_completed"])
    lesson["exercise_passed"] = bool(lesson["exercise_passed"])
    if "exercise" in lesson:
        lesson["exercise"] = json.loads(lesson["exercise"])
        lesson["example_files"] = json.loads(lesson["example_files"])
        lesson["helpers"] = json.loads(lesson["helpers"])
        lesson["example_edit"] = json.loads(lesson["example_edit"])
    return lesson


def list_lessons(user_id):
    rows = get_db().execute(
        f"""
        SELECT t.id, t.slug, t.number, t.title, t.summary, t.minutes,
               l.number AS level_number, l.title AS level_title,
               l.description AS level_description,
               {PROGRESS_COLUMNS}
        FROM tutorials t
        JOIN levels l ON l.id = t.level_id
        LEFT JOIN tutorial_progress p ON p.tutorial_id = t.id AND p.user_id = ?
        WHERE t.active = 1
        ORDER BY l.number, t.number
        """,
        (user_id,),
    ).fetchall()
    return [_lesson(r) for r in rows]


def get_lesson(user_id, slug):
    row = get_db().execute(
        f"""
        SELECT t.*, l.number AS level_number, l.title AS level_title,
               {PROGRESS_COLUMNS}
        FROM tutorials t
        JOIN levels l ON l.id = t.level_id
        LEFT JOIN tutorial_progress p ON p.tutorial_id = t.id AND p.user_id = ?
        WHERE t.slug = ? AND t.active = 1
        """,
        (user_id, slug),
    ).fetchone()
    return _lesson(row) if row else None


def _update_progress(user_id, tutorial_id, **fields):
    fields["updated_at"] = now()
    columns = ", ".join(fields)
    marks = ", ".join("?" for _ in fields)
    updates = ", ".join(f"{k} = excluded.{k}" for k in fields)
    db = get_db()
    db.execute(
        f"INSERT INTO tutorial_progress (user_id, tutorial_id, {columns}) "
        f"VALUES (?, ?, {marks}) "
        f"ON CONFLICT (user_id, tutorial_id) DO UPDATE SET {updates}",
        (user_id, tutorial_id, *fields.values()),
    )
    db.commit()


def mark_visited(user_id, tutorial_id):
    _update_progress(user_id, tutorial_id, last_visited_at=now())


def set_completed(user_id, tutorial_id, completed):
    _update_progress(
        user_id,
        tutorial_id,
        is_completed=int(completed),
        completed_at=now() if completed else None,
    )


def set_exercise_passed(user_id, tutorial_id):
    _update_progress(user_id, tutorial_id, exercise_passed=1)


def save_draft(user_id, tutorial_id, fields):
    clean = {k: v for k, v in fields.items() if k in DRAFT_FIELDS}
    if clean:
        _update_progress(user_id, tutorial_id, **clean)


def _percent(done, total):
    return round(done * 100 / total) if total else 0


def _find_continue(lessons):
    visited = [i for i, lesson in enumerate(lessons) if lesson["last_visited_at"]]
    if visited:
        last = max(visited, key=lambda i: lessons[i]["last_visited_at"])
        if not lessons[last]["is_completed"]:
            return lessons[last]
        # The latest lesson is done: offer the most recent unfinished visit,
        # then the next unfinished lesson after it.
        unfinished_visits = [i for i in visited if not lessons[i]["is_completed"]]
        if unfinished_visits:
            return lessons[max(unfinished_visits, key=lambda i: lessons[i]["last_visited_at"])]
        candidates = lessons[last + 1:] + lessons[:last]
    else:
        candidates = lessons
    return next((lesson for lesson in candidates if not lesson["is_completed"]), None)


LEVEL_GROUPS = (
    ("beginner", "Beginner", range(1, 7)),
    ("intermediate", "Intermediate", range(7, 17)),
    ("advanced", "Advanced", range(17, 100)),
)

GROUP_BLURBS = {
    "beginner": "Python basics. Start here and take one level at a time.",
    "intermediate": "Apps, local models, embeddings, and document search.",
    "advanced": "Agents, evaluation, and putting a project into production.",
}


def level_group(number):
    """Return the dashboard group id and title for a level number."""
    for group_id, title, numbers in LEVEL_GROUPS:
        if number in numbers:
            return group_id, title
    return "advanced", "Advanced"


def progress_summary(user_id, lessons=None):
    if lessons is None:
        lessons = list_lessons(user_id)
    continue_lesson = _find_continue(lessons)
    levels = {}
    for lesson in lessons:
        level = levels.setdefault(lesson["level_number"], {
            "number": lesson["level_number"],
            "title": lesson["level_title"],
            "description": lesson["level_description"],
            "total": 0,
            "completed": 0,
            "lessons": [],
        })
        group_id, group_title = level_group(level["number"])
        level["group"] = group_id
        level["group_title"] = group_title
        level["total"] += 1
        level["completed"] += lesson["is_completed"]
        level["lessons"].append(lesson)
    for level in levels.values():
        level["percent"] = _percent(level["completed"], level["total"])

    grouped = []
    for group_id, title, _numbers in LEVEL_GROUPS:
        members = [level for level in levels.values() if level["group"] == group_id]
        if members:
            total_lessons = sum(level["total"] for level in members)
            done_lessons = sum(level["completed"] for level in members)
            grouped.append({
                "id": group_id,
                "title": title,
                "blurb": GROUP_BLURBS[group_id],
                "levels": members,
                "level_count": len(members),
                "total": total_lessons,
                "completed": done_lessons,
                "percent": _percent(done_lessons, total_lessons),
            })

    if continue_lesson:
        current_group = level_group(continue_lesson["level_number"])[0]
    elif grouped:
        current_group = grouped[-1]["id"]
    else:
        current_group = None
    for group in grouped:
        group["open"] = False
        group["current"] = group["id"] == current_group
    current_path = next((group for group in grouped if group["id"] == current_group), None)
    current_level = levels.get(continue_lesson["level_number"]) if continue_lesson else None

    total = len(lessons)
    completed = sum(lesson["is_completed"] for lesson in lessons)
    return {
        "total": total,
        "completed": completed,
        "percent": _percent(completed, total),
        "exercises_passed": sum(lesson["exercise_passed"] for lesson in lessons),
        "started": any(lesson["last_visited_at"] for lesson in lessons) or completed > 0,
        "levels": list(levels.values()),
        "level_groups": grouped,
        "current_group": current_group,
        "current_path": current_path,
        "current_level": current_level,
        "continue": continue_lesson,
    }
