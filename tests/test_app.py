import sqlite3

from conftest import Client

from app import create_app
from app.models import SCHEMA

LESSON = "/api/tutorials/hello-world"


def test_pages_and_api_require_login(app):
    anon = Client(app)
    assert anon.get("/").status_code == 302
    assert anon.get("/learn/python-installation/download").status_code == 302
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
    assert [item["number"] for item in lessons] == list(range(1, 270))
    for item in lessons:
        assert client.get(f"/learn/{item['slug']}").status_code == 200
    detail = client.get(LESSON).get_json()
    assert detail["explanation"] and detail["technical"] and detail["real_world"]
    assert "solution" not in detail["exercise"] and "tests" not in detail["exercise"]
    assert client.get("/learn/nope").status_code == 404
    page = client.get("/learn/python-installation").get_data(as_text=True)
    assert "Download .md" in page
    assert "/learn/python-installation/download" in page
    assert 'src="/static/images/python-code-execution.gif"' in page
    assert "/static/gif-player.js" in page
    assert "/static/vendor/omggif/omggif.js" in page
    gif = client.get("/static/images/python-code-execution.gif")
    assert gif.status_code == 200
    assert gif.mimetype == "image/gif"
    llm_page = client.get("/learn/what-is-an-llm").get_data(as_text=True)
    assert 'src="/static/images/what-is-an-llm.gif"' in llm_page
    llm_gif = client.get("/static/images/what-is-an-llm.gif")
    assert llm_gif.status_code == 200
    assert llm_gif.mimetype == "image/gif"
    gen_page = client.get("/learn/generative-ai-fundamentals").get_data(as_text=True)
    assert 'src="/static/images/generative-ai-fundamentals.gif"' in gen_page
    gen_gif = client.get("/static/images/generative-ai-fundamentals.gif")
    assert gen_gif.status_code == 200
    assert gen_gif.mimetype == "image/gif"
    transformer_page = client.get("/learn/transformer-architecture").get_data(as_text=True)
    assert 'src="/static/images/transformer-architecture.gif"' in transformer_page
    transformer_gif = client.get("/static/images/transformer-architecture.gif")
    assert transformer_gif.status_code == 200
    assert transformer_gif.mimetype == "image/gif"
    download = client.get("/learn/python-installation/download")
    assert download.status_code == 200
    assert download.mimetype == "text/markdown"
    assert download.headers["Content-Disposition"] == 'attachment; filename="1-python-installation.md"'
    body = download.get_data(as_text=True)
    assert body.startswith("# Lesson 1: Python installation")
    assert "Slug: `python-installation`" in body
    assert "Python is the program that reads your instructions" in body
    assert "Major version:" in body
    assert "print(f\"Major version:" not in body
    hello = client.get("/learn/hello-world/download").get_data(as_text=True)
    assert hello.startswith("# Lesson 2: Hello World")
    assert client.get("/learn/nope/download").status_code == 404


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
                       .replace("example_edit TEXT NOT NULL DEFAULT 'null',", "")
                       .replace("role TEXT NOT NULL DEFAULT 'user',", ""))
    conn.close()
    create_app({"DATA_DIR": str(tmp_path), "DATABASE": str(path), "SECRET_KEY": "t"})
    conn = sqlite3.connect(path)
    columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
    conn.close()
    assert "role" in columns


def test_runner_unavailable(client, app):
    app.config.update(RUNNER_EXECUTOR=None, RUNNER_URL="http://127.0.0.1:9")
    assert client.send("POST", "/api/run", {"code": "print(1)"}).status_code == 503


def test_admin_page_and_roles(tmp_path):
    app = create_app({"TESTING": True, "DATA_DIR": str(tmp_path), "SECRET_KEY": "test",
                      "ADMIN_USERNAME": "boss", "SHEETS_SCRIPT_URL": "", "SHEETS_SECRET": ""})
    learner = Client(app).register("alice")
    assert learner.get("/admin").status_code == 403
    admin = Client(app).register("boss")
    page = admin.get("/admin")
    assert page.status_code == 200
    html = page.get_data(as_text=True)
    assert "Class progress" in html and "Google Sheets is not connected yet" in html
    assert "Admin" in admin.get("/").get_data(as_text=True)
    assert "Admin" not in learner.get("/").get_data(as_text=True)


def test_progress_syncs_without_passwords(tmp_path):
    posted = []

    def fake_post(body):
        posted.append(body)
        if body["action"] == "roster":
            users = [item["user"] for item in posted if item["action"] == "upsert"]
            progress = [item["progress"] for item in posted if item["action"] == "upsert"]
            return {"ok": True, "users": users[-1:] and users, "progress": progress}
        return {"ok": True}

    app = create_app({
        "TESTING": True, "DATA_DIR": str(tmp_path), "SECRET_KEY": "test",
        "ADMIN_USERNAME": "boss",
        "SHEETS_SCRIPT_URL": "https://script.google.com/macros/s/demo/exec",
        "SHEETS_SECRET": "class-secret",
        "SHEETS_POST": fake_post,
        "RUNNER_EXECUTOR": None,
    })
    admin = Client(app).register("boss")
    admin.send("PUT", "/api/tutorials/hello-world/completion", {"is_completed": True})
    upserts = [item for item in posted if item["action"] == "upsert"]
    assert upserts
    latest = upserts[-1]
    assert latest["secret"] == "class-secret"
    assert latest["user"]["username"] == "boss" and latest["user"]["role"] == "admin"
    assert latest["progress"]["completed"] == 1
    assert any(row["slug"] == "hello-world" and row["is_completed"] == 1 for row in latest["lessons"])
    assert "password" not in latest and "password_hash" not in latest["user"]
    html = admin.get("/admin").get_data(as_text=True)
    assert "boss" in html and "hello-world" not in html
    assert "Hello World" in html or "Python installation" in html or "Finished" in html or "%" in html


def test_reregister_restores_sheet_progress(tmp_path):
    store = {"users": [], "progress": [], "lessons": []}

    def fake_post(body):
        if body["action"] == "progress":
            username = body["username"].lower()
            lessons = [row for row in store["lessons"] if row["username"].lower() == username]
            return {"ok": True, "lessons": lessons}
        if body["action"] == "roster":
            return {"ok": True, "users": store["users"], "progress": store["progress"]}
        if body["action"] == "upsert":
            store["users"] = [row for row in store["users"] if row["username"].lower() != body["user"]["username"].lower()]
            store["progress"] = [row for row in store["progress"] if row["username"].lower() != body["progress"]["username"].lower()]
            store["lessons"] = [row for row in store["lessons"] if row["username"].lower() != body["user"]["username"].lower()]
            store["users"].append(body["user"])
            store["progress"].append(body["progress"])
            store["lessons"].extend(body.get("lessons") or [])
            return {"ok": True}
        return {"ok": False, "error": "unknown action"}

    first = create_app({
        "TESTING": True, "DATA_DIR": str(tmp_path / "one"), "SECRET_KEY": "test",
        "SHEETS_SCRIPT_URL": "https://script.google.com/macros/s/demo/exec",
        "SHEETS_SECRET": "class-secret",
        "SHEETS_POST": fake_post,
        "ADMIN_USERNAME": "",
    })
    client = Client(first).register("alice")
    client.send("PUT", "/api/tutorials/hello-world/completion", {"is_completed": True})
    assert store["progress"][-1]["completed"] == 1

    second = create_app({
        "TESTING": True, "DATA_DIR": str(tmp_path / "two"), "SECRET_KEY": "test",
        "SHEETS_SCRIPT_URL": "https://script.google.com/macros/s/demo/exec",
        "SHEETS_SECRET": "class-secret",
        "SHEETS_POST": fake_post,
        "ADMIN_USERNAME": "",
    })
    restored = Client(second).register("alice", password="new-password")
    lesson = restored.get("/api/tutorials/hello-world").get_json()
    assert lesson["is_completed"]
    assert store["progress"][-1]["completed"] == 1
    assert restored.get("/api/progress").get_json()["completed"] == 1


def test_sheet_outage_keeps_local_progress(tmp_path):
    def fail(_body):
        raise RuntimeError("offline")

    app = create_app({
        "TESTING": True, "DATA_DIR": str(tmp_path), "SECRET_KEY": "test",
        "SHEETS_SCRIPT_URL": "https://script.google.com/macros/s/demo/exec",
        "SHEETS_SECRET": "class-secret",
        "SHEETS_POST": fail,
        "ADMIN_USERNAME": "",
    })
    client = Client(app).register("alice")
    resp = client.send("PUT", "/api/tutorials/hello-world/completion", {"is_completed": True})
    assert resp.status_code == 200 and resp.get_json()["is_completed"]
    conn = sqlite3.connect(app.config["DATABASE"])
    queued = conn.execute("SELECT COUNT(*) FROM sheet_sync").fetchone()[0]
    conn.close()
    assert queued == 1


def test_reseed_keeps_progress(client, app):
    client.send("PUT", f"{LESSON}/completion", {"is_completed": True})
    restarted = Client(create_app({"DATABASE": app.config["DATABASE"], "SECRET_KEY": "test",
                                   "DATA_DIR": app.config["DATABASE"] + "-dir"}))
    restarted.http.post("/login", data={"username": "alice", "password": "password123",
                                        "csrf_token": restarted.token})
    assert restarted.get(LESSON).get_json()["is_completed"]
