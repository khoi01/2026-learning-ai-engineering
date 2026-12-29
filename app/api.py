"""JSON API for lessons, progress and code execution."""

from flask import Blueprint, abort, g, jsonify, request

from . import checker, models, runner_client, sheets
from .auth import login_required

bp = Blueprint("api", __name__, url_prefix="/api")

MAX_CODE = 20000
MAX_STDIN = 5000
MAX_NOTES = 20000


@bp.before_request
@login_required
def require_login():
    return None


@bp.errorhandler(runner_client.RunnerUnavailable)
def runner_down(_exc):
    return jsonify(error="The code runner is unavailable right now. Try again in a moment."), 503


def _body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, description="Send a JSON object.")
    return data


def _text(data, key, limit, *, required=False, nullable=False):
    value = data.get(key, None if required or nullable else "")
    if value is None and nullable and key in data:
        return None
    if not isinstance(value, str):
        abort(400, description=f"'{key}' must be a string.")
    if len(value) > limit:
        abort(400, description=f"'{key}' is longer than {limit} characters.")
    if "\x00" in value:
        abort(400, description=f"'{key}' contains invalid characters.")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        abort(400, description=f"'{key}' contains invalid characters.")
    return value


def _lesson_or_404(slug):
    lesson = models.get_lesson(g.user["id"], slug)
    if lesson is None:
        abort(404, description="Tutorial not found.")
    return lesson


def _brief(lesson):
    if lesson is None:
        return None
    keys = ("slug", "number", "title", "summary", "minutes", "level_number",
            "is_completed", "completed_at", "exercise_passed", "last_visited_at")
    return {k: lesson[k] for k in keys}


def _summary(slug):
    summary = models.progress_summary(g.user["id"])
    lesson = _lesson_or_404(slug)
    level = next(lv for lv in summary["levels"] if lv["number"] == lesson["level_number"])
    return {
        "slug": slug,
        "is_completed": lesson["is_completed"],
        "completed_at": lesson["completed_at"],
        "progress": {k: summary[k] for k in ("total", "completed", "percent")},
        "level": {k: level[k] for k in ("number", "total", "completed", "percent")},
    }


@bp.get("/tutorials")
def tutorials():
    return jsonify(tutorials=[_brief(item) for item in models.list_lessons(g.user["id"])])


@bp.get("/tutorials/<slug>")
def tutorial(slug):
    lesson = _lesson_or_404(slug)
    data = _brief(lesson)
    for key in ("level_title", "explanation", "technical", "real_world", "example_code",
                "example_stdin", "example_files", "expected_output", "saved_code", "saved_exercise_code", "notes"):
        data[key] = lesson[key]
    exercise = lesson["exercise"]
    data["exercise"] = {
        "instructions": exercise["instructions"],
        "starter_code": exercise.get("starter_code", ""),
        "sample_stdin": exercise.get("sample_stdin", ""),
        "files": exercise.get("files", {}),
    }
    return jsonify(data)


@bp.put("/tutorials/<slug>/completion")
def completion(slug):
    lesson = _lesson_or_404(slug)
    value = _body().get("is_completed")
    if not isinstance(value, bool):
        abort(400, description="'is_completed' must be true or false.")
    if value != lesson["is_completed"]:
        models.set_completed(g.user["id"], lesson["id"], value)
        sheets.schedule_sync(g.user["id"])
    return jsonify(_summary(slug))


@bp.put("/tutorials/<slug>/draft")
def draft(slug):
    lesson = _lesson_or_404(slug)
    data = _body()
    fields = {}
    for key in ("saved_code", "saved_exercise_code"):
        if key in data:
            fields[key] = _text(data, key, MAX_CODE, nullable=True)
    if "notes" in data:
        fields["notes"] = _text(data, "notes", MAX_NOTES)
    if not fields:
        abort(400, description="Send saved_code, saved_exercise_code or notes.")
    models.save_draft(g.user["id"], lesson["id"], fields)
    return jsonify(saved=True)


@bp.post("/run")
def run():
    data = _body()
    code = _text(data, "code", MAX_CODE, required=True)
    stdin = _text(data, "stdin", MAX_STDIN)
    # Supporting files only ever come from the lesson content.
    files, helpers = {}, []
    slug = _text(data, "slug", 100)
    if slug:
        lesson = _lesson_or_404(slug)
        helpers = lesson["helpers"]
        if data.get("part") == "exercise":
            code, files = checker.prepare_run(
                lesson["exercise"].get("edit"), code, lesson["exercise"].get("files", {}))
        else:
            code, files = checker.prepare_run(lesson["example_edit"], code, lesson["example_files"])
    return jsonify(runner_client.execute(code, stdin, files, helpers))


@bp.post("/tutorials/<slug>/exercise/check")
def check(slug):
    lesson = _lesson_or_404(slug)
    code = _text(_body(), "code", MAX_CODE, required=True)
    result = checker.check_exercise(lesson["exercise"], code)
    if result["passed"]:
        models.set_exercise_passed(g.user["id"], lesson["id"])
        sheets.schedule_sync(g.user["id"])
    result["exercise_passed"] = result["passed"] or lesson["exercise_passed"]
    return jsonify(result)


@bp.get("/progress")
def progress():
    summary = models.progress_summary(g.user["id"])
    return jsonify(
        total=summary["total"],
        completed=summary["completed"],
        percent=summary["percent"],
        exercises_passed=summary["exercises_passed"],
        levels=[{k: lv[k] for k in ("number", "title", "total", "completed", "percent")}
                for lv in summary["levels"]],
        next=_brief(summary["continue"]),
    )
