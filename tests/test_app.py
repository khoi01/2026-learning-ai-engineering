import sqlite3

from conftest import Client

from app import create_app
from app.models import SCHEMA

LESSON = "/api/tutorials/hello-world"


def test_pages_and_api_require_login(app):
    anon = Client(app)
    assert anon.get("/").status_code == 302
    assert anon.get("/api/tutorials").status_code == 401
    assert anon.send("POST", "/api/run", {"code": "print(1)"}).status_code == 401


def test_csrf_required(client):
    resp = client.http.put(f"{LESSON}/completion", json={"is_completed": True})
    assert resp.status_code == 403
    assert client.http.post("/logout").status_code == 400


def test_login_logout_and_validation(client, app):
    client.http.post("/logout", data={"csrf_token": client.token})
    assert client.get("/api/progress").status_code == 401

    other = Client(app)
    bad = other.http.post("/login", data={"username": "alice", "password": "wrong-pass", "csrf_token": other.token})
    assert bad.status_code == 401
    dup = other.http.post("/register", data={"username": "ALICE", "password": "password123",
                                             "confirm": "password123", "csrf_token": other.token})
    assert dup.status_code == 400
    ok = other.http.post("/login", data={"username": "alice", "password": "password123",
                                         "csrf_token": other.token, "next": "//evil.example"})
    assert ok.status_code == 302 and ok.headers["Location"] == "/"


def test_lessons_render_and_hide_solutions(client):
    lessons = client.get("/api/tutorials").get_json()["tutorials"]
    assert [item["number"] for item in lessons] == list(range(1, 106))
    for item in lessons:
        assert client.get(f"/learn/{item['slug']}").status_code == 200
    detail = client.get(LESSON).get_json()
    assert detail["explanation"] and detail["technical"] and detail["real_world"]
    assert "solution" not in detail["exercise"] and "tests" not in detail["exercise"]
    assert client.get("/learn/nope").status_code == 404


def test_completion_and_continue(client):
    client.get("/learn/variables")
    assert client.get("/api/progress").get_json()["next"]["slug"] == "variables"

    resp = client.send("PUT", "/api/tutorials/variables/completion", {"is_completed": True}).get_json()
    assert resp["is_completed"] and resp["completed_at"]
    assert resp["progress"]["completed"] == 1
    assert client.get("/api/progress").get_json()["next"]["slug"] == "data-types"

    resp = client.send("PUT", "/api/tutorials/variables/completion", {"is_completed": False}).get_json()
    assert not resp["is_completed"] and resp["completed_at"] is None
    assert client.send("PUT", f"{LESSON}/completion", {"is_completed": "yes"}).status_code == 400


def test_drafts_are_partial_and_resettable(client):
    client.send("PUT", f"{LESSON}/draft", {"saved_code": "print('mine')"})
    client.send("PUT", f"{LESSON}/draft", {"notes": "remember quotes"})
    detail = client.get(LESSON).get_json()
    assert detail["saved_code"] == "print('mine')" and detail["notes"] == "remember quotes"
    assert "remember quotes" in client.get("/learn/hello-world").get_data(as_text=True)
    client.send("PUT", f"{LESSON}/draft", {"saved_code": None})
    assert client.get(LESSON).get_json()["saved_code"] is None
    assert client.send("PUT", f"{LESSON}/draft", {"is_completed": True}).status_code == 400


def test_progress_is_per_user(client, app):
    client.send("PUT", f"{LESSON}/completion", {"is_completed": True})
    client.send("PUT", f"{LESSON}/draft", {"notes": "private"})
    bob = Client(app).register("bob")
    detail = bob.get(LESSON).get_json()
    assert not detail["is_completed"] and detail["notes"] == ""


def test_run_and_check(client):
    run = client.send("POST", "/api/run", {"code": "print('Hi ' + input('> '))", "stdin": "Ann"}).get_json()
    assert run["stdout"] == "> Ann\nHi Ann\n"

    wrong = client.send("POST", f"{LESSON}/exercise/check", {"code": "print('nope')"}).get_json()
    assert not wrong["passed"] and wrong["details"]["output"] == "nope\n"

    code = "print('Welcome to Python!\\nLet us write some code.\\nSteps: 1-2-3')"
    right = client.send("POST", f"{LESSON}/exercise/check", {"code": code}).get_json()
    assert right["passed"]
    detail = client.get(LESSON).get_json()
    assert detail["exercise_passed"] and not detail["is_completed"]


def test_supporting_files(client):
    code = "from shop.billing import subtotal\nprint(subtotal([1, 2]))"
    for part in ("example", "exercise"):
        run = client.send("POST", "/api/run", {"code": code, "slug": "packages", "part": part}).get_json()
        assert run["stdout"] == "3\n"
    plain = client.send("POST", "/api/run", {"code": code, "files": {"shop.py": ""}}).get_json()
    assert "ModuleNotFoundError" in plain["stderr"]
    assert "shop/billing.py" in client.get("/learn/packages").get_data(as_text=True)


def test_editable_files(client):
    for part in ("example", "exercise"):
        body = {"code": "FROM python:3.12-slim\nEXPOSE 8000", "slug": "docker", "part": part}
        run = client.send("POST", "/api/run", body).get_json()
        assert run["stdout"] == "Base image: python:3.12-slim\nExpose port: 8000\n"
        body["code"] = "import os"
        run = client.send("POST", "/api/run", body).get_json()
        assert run["status"] == "error" and "not a Dockerfile instruction" in run["stderr"]

    run = client.send("POST", "/api/run", {"code": "services: [", "slug": "docker-compose",
                                           "part": "exercise"}).get_json()
    assert run["status"] == "error" and "not valid YAML" in run["stderr"]

    check = client.send("POST", "/api/tutorials/docker/exercise/check", {"code": "FROM alpine"}).get_json()
    assert not check["passed"] and "python:3.12-slim" in check["message"]

    page = client.get("/learn/html-templates").get_data(as_text=True)
    assert '<span class="file">templates/scores.html</span>' in page
    assert '<span class="file">main.py</span>' in client.get("/learn/flask").get_data(as_text=True)


def test_structure_and_function_checks(client):
    url = "/api/tutorials/while-loops/exercise/check"
    resp = client.send("POST", url, {"code": "print('Months needed: 4')"}).get_json()
    assert "while loop" in resp["message"]

    url = "/api/tutorials/default-arguments/exercise/check"
    code = "def welcome(name, title='Guest'):\n    return 'Welcome, Guest ' + name"
    resp = client.send("POST", url, {"code": code}).get_json()
    assert not resp["passed"] and "Dr Lee" in resp["message"]


def test_per_test_files(client):
    code = "print('Aina\\nChen\\nPresent today: 2')"
    resp = client.send("POST", "/api/tutorials/read-text-files/exercise/check", {"code": code}).get_json()
    assert not resp["passed"] and "Present Fay" in resp["details"]["files"]


def test_old_database_is_migrated(tmp_path):
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA.replace("example_files TEXT NOT NULL DEFAULT '{}',", "")
                       .replace("helpers TEXT NOT NULL DEFAULT '[]',", "")
                       .replace("example_edit TEXT NOT NULL DEFAULT 'null',", ""))
    conn.close()
    create_app({"DATA_DIR": str(tmp_path), "DATABASE": str(path), "SECRET_KEY": "t"})


def test_runner_unavailable(client, app):
    app.config.update(RUNNER_EXECUTOR=None, RUNNER_URL="http://127.0.0.1:9")
    assert client.send("POST", "/api/run", {"code": "print(1)"}).status_code == 503


def test_reseed_keeps_progress(client, app):
    client.send("PUT", f"{LESSON}/completion", {"is_completed": True})
    restarted = Client(create_app({"DATABASE": app.config["DATABASE"], "SECRET_KEY": "test",
                                   "DATA_DIR": app.config["DATABASE"] + "-dir"}))
    restarted.http.post("/login", data={"username": "alice", "password": "password123",
                                        "csrf_token": restarted.token})
    assert restarted.get(LESSON).get_json()["is_completed"]
