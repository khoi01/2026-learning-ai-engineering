"""Sync local progress to a Google Sheet through Apps Script."""

import json
import logging
import threading
import urllib.error
import urllib.request
from urllib.parse import urlparse

from flask import current_app

from . import models

log = logging.getLogger(__name__)
SCRIPT_HOSTS = {"script.google.com", "script.googleusercontent.com"}


class SheetActionUnsupported(RuntimeError):
    """The deployed Apps Script does not know this action yet."""


def configured():
    url = (current_app.config.get("SHEETS_SCRIPT_URL") or "").strip()
    secret = (current_app.config.get("SHEETS_SECRET") or "").strip()
    return bool(url and secret and _allowed_url(url))


def _allowed_url(url):
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.hostname in SCRIPT_HOSTS and bool(parsed.path)


def schedule_sync(user_id):
    if not configured():
        return
    models.queue_sync(user_id)
    if current_app.config.get("TESTING") or current_app.config.get("SHEETS_POST"):
        flush_user(user_id)
        return
    app = current_app._get_current_object()
    threading.Thread(target=_flush_in_app, args=(app, user_id), daemon=True).start()


def flush_pending():
    if not configured():
        return
    for user_id in models.pending_sync_ids():
        flush_user(user_id)


def flush_user(user_id):
    if not configured():
        return False
    user = models.get_user(user_id)
    if user is None:
        models.clear_sync(user_id)
        return False
    try:
        try:
            remote = fetch_user_progress(user["username"])
        except SheetActionUnsupported:
            remote = None
        if remote is not None:
            models.apply_remote_progress(user_id, remote)
        payload = models.sheet_payload(user_id)
        if payload is None:
            models.clear_sync(user_id)
            return False
        _post({"action": "upsert", **payload})
    except Exception as exc:
        log.warning("Sheet sync failed for user %s: %s", user_id, exc)
        models.mark_sync_error(user_id, str(exc))
        return False
    models.clear_sync(user_id)
    return True


def fetch_roster():
    if not configured():
        raise RuntimeError("Google Sheets sync is not configured.")
    data = _post({"action": "roster"})
    if not data.get("ok"):
        raise RuntimeError(data.get("error") or "The sheet could not be read.")
    return {
        "users": data.get("users") or [],
        "progress": data.get("progress") or [],
    }


def fetch_user_progress(username):
    if not configured():
        raise RuntimeError("Google Sheets sync is not configured.")
    data = _post({"action": "progress", "username": username})
    if not data.get("ok"):
        error = data.get("error") or "The sheet could not be read."
        if error == "unknown action":
            raise SheetActionUnsupported(error)
        raise RuntimeError(error)
    lessons = data.get("lessons") or []
    if not isinstance(lessons, list):
        raise RuntimeError("Google Sheets returned an unexpected progress list.")
    return lessons


def restore_progress(user_id):
    """Pull this username's lesson progress from the class sheet, if it is configured."""
    if not configured():
        return False
    user = models.get_user(user_id)
    if user is None:
        return False
    try:
        models.apply_remote_progress(user_id, fetch_user_progress(user["username"]))
    except SheetActionUnsupported:
        return False
    except Exception as exc:
        log.warning("Could not restore sheet progress for user %s: %s", user_id, exc)
        models.queue_sync(user_id)
        return False
    return True


def _post(payload):
    body = dict(payload)
    body["secret"] = current_app.config["SHEETS_SECRET"]
    sender = current_app.config.get("SHEETS_POST")
    if sender:
        return sender(body)
    request = urllib.request.Request(
        current_app.config["SHEETS_SCRIPT_URL"],
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach Google Sheets: {exc.reason}") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError("Google Sheets returned an unreadable response.") from exc
    if not isinstance(data, dict):
        raise RuntimeError("Google Sheets returned an unexpected response.")
    if data.get("ok") is False and payload.get("action") not in ("roster", "progress"):
        raise RuntimeError(data.get("error") or "Google Sheets rejected the update.")
    return data


def _flush_in_app(app, user_id):
    with app.app_context():
        flush_user(user_id)
