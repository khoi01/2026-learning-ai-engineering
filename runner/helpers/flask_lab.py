"""Adapt Flask for short sandbox runs and give exercise checks a test client."""

import sys
from urllib.parse import urlsplit

from flask import Flask

_checking = len(sys.argv) > 1 and sys.argv[1] == "check"


def _skip_run(self, *args, **kwargs):
    if not _checking:
        print("[app.run() skipped: this editor cannot host a server. Use app.test_client().]")


# A real server would block until the run times out.
Flask.run = _skip_run

def _raise_errors(self, error):
    """Show a failing route as a normal traceback instead of a bare 500 page."""
    raise error


Flask.handle_exception = _raise_errors


class Client:
    """A test client whose requests fail with readable feedback."""

    def __init__(self, app):
        assert isinstance(app, Flask), "Create a Flask app and name it 'app'."
        self.app = app
        app.config["PROPAGATE_EXCEPTIONS"] = True
        self.http = app.test_client()

    def send(self, method, path, status=None, **kwargs):
        label = f"{method} {path}"
        try:
            response = self.http.open(path, method=method, **kwargs)
        except Exception as exc:
            raise AssertionError(f"{label} failed with {type(exc).__name__}: {exc}")
        if status is not None:
            allowed = status if isinstance(status, tuple) else (status,)
            wanted = "a redirect" if isinstance(status, tuple) else status
            hint = ""
            if response.status_code == 404:
                hint = " Check that the route exists."
            elif response.status_code == 405:
                hint = f" Check that the route accepts {method}."
            assert response.status_code in allowed, \
                f"{label} returned status {response.status_code}, expected {wanted}.{hint}"
        return response

    def text(self, path, status=200, method="GET", **kwargs):
        return self.send(method, path, status, **kwargs).get_data(as_text=True).strip()

    def json(self, method, path, status=200, **kwargs):
        data = self.send(method, path, status, **kwargs).get_json(silent=True)
        assert data is not None, f"{method} {path} should return JSON, for example a dict or list."
        return data

    def redirect(self, method, path, target, **kwargs):
        response = self.send(method, path, (301, 302, 303, 307, 308), **kwargs)
        where = urlsplit(response.headers.get("Location", "")).path
        assert where == target, f"{method} {path} redirected to {where!r}, expected {target!r}."
        return response

    def session(self):
        try:
            with self.http.session_transaction() as values:
                return dict(values)
        except RuntimeError as exc:
            raise AssertionError(str(exc))


def client(user, name="app"):
    return Client(user.get(name))
