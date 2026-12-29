"""HTML pages."""

from flask import Blueprint, abort, g, redirect, render_template, url_for

from . import models, sheets
from .auth import admin_required, login_required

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
    sheets.schedule_sync(user_id)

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


@bp.get("/admin")
@admin_required
def admin():
    sheets.flush_pending()
    roster, error = None, None
    if sheets.configured():
        try:
            roster = sheets.fetch_roster()
        except Exception as exc:
            error = str(exc)
    return render_template(
        "admin.html",
        configured=sheets.configured(),
        roster=roster,
        error=error,
        local_users=models.list_users(),
    )


@bp.post("/admin/sync")
@admin_required
def admin_sync():
    sheets.schedule_sync(g.user["id"])
    sheets.flush_pending()
    return redirect(url_for("views.admin"))
