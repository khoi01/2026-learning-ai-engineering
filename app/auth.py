"""Registration, sessions and CSRF protection."""

import hmac
import re
import secrets
from functools import wraps

from flask import (
    Blueprint, abort, current_app, g, jsonify, redirect, render_template,
    request, session, url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from . import models, sheets

bp = Blueprint("auth", __name__)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
MIN_PASSWORD = 8
MAX_PASSWORD = 128
_DUMMY_HASH = generate_password_hash("timing-equaliser")


def csrf_token():
    token = session.get("csrf")
    if not token:
        token = session["csrf"] = secrets.token_urlsafe(32)
    return token


def _is_api():
    return request.path.startswith("/api/")


def init_app(app):
    app.register_blueprint(bp)
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def load_user_and_check_csrf():
        g.user = None
        if request.endpoint in ("static", "health"):
            return None
        user_id = session.get("user_id")
        if user_id is not None:
            g.user = models.get_user(user_id)
            if g.user is None:
                session.clear()
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            expected = session.get("csrf", "")
            sent = request.headers.get("X-CSRF-Token") or request.form.get("csrf_token", "")
            if not expected or not hmac.compare_digest(expected.encode(), sent.encode()):
                message = "Your session expired. Reload the page and try again."
                if _is_api():
                    return jsonify(error=message), 403
                abort(400, description=message)
        return None


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403, description="This page is only for admin accounts.")
        return view(*args, **kwargs)
    return wrapped


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            if _is_api():
                return jsonify(error="Please log in."), 401
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def _start_session(user_id):
    session.clear()
    session.permanent = True
    session["user_id"] = user_id
    csrf_token()


def _safe_next():
    target = request.values.get("next", "")
    if target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for("views.dashboard")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("views.dashboard"))
    if not current_app.config["ALLOW_REGISTRATION"]:
        abort(403, description="Registration is turned off.")
    error, username = None, ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")
        if not USERNAME_RE.match(username):
            error = "Username must be 3–32 characters: letters, numbers, dots, dashes or underscores."
        elif not MIN_PASSWORD <= len(password) <= MAX_PASSWORD:
            error = f"Password must be between {MIN_PASSWORD} and {MAX_PASSWORD} characters."
        elif password != confirm:
            error = "The passwords do not match."
        else:
            role = "admin" if username.lower() == current_app.config["ADMIN_USERNAME"].lower() else "user"
            user_id = models.create_user(username, generate_password_hash(password), role=role)
            if user_id is not None:
                sheets.restore_progress(user_id)
                sheets.schedule_sync(user_id)
                _start_session(user_id)
                return redirect(url_for("views.dashboard"))
            error = "That username is already taken."
    return render_template("auth.html", mode="register", error=error, username=username), 400 if error else 200


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("views.dashboard"))
    error, username = None, ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")[: MAX_PASSWORD + 1]
        user = models.get_user_by_name(username)
        valid = check_password_hash(user["password_hash"] if user else _DUMMY_HASH, password)
        if user and valid:
            models.promote_admin(current_app.config["ADMIN_USERNAME"])
            user = models.get_user(user["id"])
            sheets.restore_progress(user["id"])
            sheets.schedule_sync(user["id"])
            _start_session(user["id"])
            return redirect(_safe_next())
        error = "Incorrect username or password."
    return render_template(
        "auth.html", mode="login", error=error, username=username,
        next_url=request.values.get("next", ""),
    ), 401 if error else 200


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
