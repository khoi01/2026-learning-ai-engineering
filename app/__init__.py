"""Flask application factory."""

import os
import secrets
from contextlib import closing
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

import markdown
from flask import Flask, jsonify, render_template, request
from markupsafe import Markup
from werkzeug.exceptions import HTTPException

from . import models
from .seed import seed

ROOT = Path(__file__).resolve().parent.parent


def _secret_key(data_dir):
    """Persist a generated key so sessions survive restarts and are shared by workers."""
    path = data_dir / "secret_key"
    if not path.exists():
        tmp = data_dir / f".secret_key.{os.getpid()}.{secrets.token_hex(4)}"
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
        try:
            os.link(tmp, path)  # Atomic: the first worker wins.
        except FileExistsError:
            pass
        finally:
            tmp.unlink()
    return path.read_text().strip()


def _init_database(path, content_dir):
    with closing(models.connect(path)) as conn:
        models.init_db(conn)
        seed(conn, content_dir)


@lru_cache(maxsize=512)
def render_markdown(text):
    # Lesson content comes only from the repository's trusted YAML files.
    return Markup(markdown.markdown(text or "", extensions=["fenced_code", "tables", "sane_lists"]))


def create_app(config=None):
    app = Flask(__name__)
    data_dir = Path((config or {}).get("DATA_DIR") or os.environ.get("DATA_DIR") or ROOT / "instance")
    data_dir.mkdir(parents=True, exist_ok=True)

    app.config.update(
        DATABASE=str(data_dir / "tutorials.db"),
        CONTENT_DIR=str(ROOT / "content"),
        RUNNER_URL=os.environ.get("RUNNER_URL", "http://127.0.0.1:8000"),
        ALLOW_REGISTRATION=os.environ.get("ALLOW_REGISTRATION", "true").lower() in ("1", "true", "yes"),
        ADMIN_USERNAME=os.environ.get("ADMIN_USERNAME", "").strip(),
        SHEETS_SCRIPT_URL=os.environ.get("SHEETS_SCRIPT_URL", "").strip(),
        SHEETS_SECRET=os.environ.get("SHEETS_SECRET", "").strip(),
        MAX_CONTENT_LENGTH=256 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(days=14),
    )
    app.config.update(config or {})
    app.config["SECRET_KEY"] = (
        app.config.get("SECRET_KEY") or os.environ.get("SECRET_KEY") or _secret_key(data_dir)
    )

    _init_database(app.config["DATABASE"], app.config["CONTENT_DIR"])
    app.teardown_appcontext(models.close_db)
    app.jinja_env.filters["markdown"] = render_markdown

    from . import api, auth, sheets, views

    auth.init_app(app)
    app.register_blueprint(views.bp)
    app.register_blueprint(api.bp)

    with app.app_context():
        models.promote_admin(app.config["ADMIN_USERNAME"])
        if not app.config.get("TESTING"):
            sheets.flush_pending()

    @app.get("/health")
    def health():
        models.get_db().execute("SELECT 1")
        return jsonify(status="ok")

    @app.errorhandler(HTTPException)
    def http_error(exc):
        if request.path.startswith("/api/"):
            return jsonify(error=exc.description), exc.code
        return render_template("error.html", error=exc), exc.code

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
        )
        return response

    return app
