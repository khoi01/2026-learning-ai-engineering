"""HTML pages."""

from flask import Blueprint, abort, g, render_template

from . import models
from .auth import login_required

bp = Blueprint("views", __name__)


@bp.get("/")
@login_required
def dashboard():
    return render_template("dashboard.html", progress=models.progress_summary(g.user["id"]))


@bp.get("/learn/<slug>")
@login_required
def lesson(slug):
    user_id = g.user["id"]
    current = models.get_lesson(user_id, slug)
    if current is None:
        abort(404, description="That lesson does not exist.")
    models.mark_visited(user_id, current["id"])

    lessons = models.list_lessons(user_id)
    index = next(i for i, item in enumerate(lessons) if item["id"] == current["id"])
    progress = models.progress_summary(user_id, lessons)
    level = next(lv for lv in progress["levels"] if lv["number"] == current["level_number"])

    exercise = current["exercise"]
    state = {
        "slug": slug,
        "example": {
            "original": current["example_code"],
            "code": current["saved_code"] if current["saved_code"] is not None else current["example_code"],
            "stdin": current["example_stdin"],
        },
        "exercise": {
            "original": exercise.get("starter_code", ""),
            "code": (current["saved_exercise_code"] if current["saved_exercise_code"] is not None
                     else exercise.get("starter_code", "")),
            "stdin": exercise.get("sample_stdin", ""),
        },
        "completed": current["is_completed"],
    }
    return render_template(
        "lesson.html",
        lesson=current,
        level=level,
        progress=progress,
        prev_lesson=lessons[index - 1] if index > 0 else None,
        next_lesson=lessons[index + 1] if index + 1 < len(lessons) else None,
        state=state,
    )
