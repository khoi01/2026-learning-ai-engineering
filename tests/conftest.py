import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "runner"))

import executor  # noqa: E402
from app import create_app  # noqa: E402


class Client:
    """Test client wrapper that sends the CSRF token."""

    def __init__(self, app):
        self.http = app.test_client()
        self.token = self.read_token("/login")

    def read_token(self, path):
        html = self.http.get(path).get_data(as_text=True)
        return re.search(r'name="csrf-token" content="([^"]+)"', html).group(1)

    def register(self, name="alice", password="password123"):
        resp = self.http.post("/register", data={
            "username": name, "password": password, "confirm": password, "csrf_token": self.token})
        assert resp.status_code == 302
        self.token = self.read_token("/")
        return self

    def get(self, path):
        return self.http.get(path)

    def send(self, method, path, body):
        return self.http.open(path, method=method, json=body, headers={"X-CSRF-Token": self.token})


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DATA_DIR": str(tmp_path), "SECRET_KEY": "test",
                       "RUNNER_EXECUTOR": executor.execute, "ADMIN_USERNAME": "",
                       "SHEETS_SCRIPT_URL": "", "SHEETS_SECRET": ""})


@pytest.fixture
def client(app):
    return Client(app).register()
