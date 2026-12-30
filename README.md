# From Zero to Hero (AI Engineering)

A Flask app for learning Python, with accounts, progress tracking, a live code editor, auto-checked exercises and auto-saved code and notes. Each computer keeps its own accounts in SQLite. When Google Sheets is configured, lesson progress also syncs to a shared class sheet. Levels 1–18 are included.

## Prepare this computer

This project needs Git, GitHub Desktop and Docker Desktop. The setup script checks those tools and installs anything that is missing.

On a Mac, from the project folder:

```bash
bash scripts/setup-macos.sh
```

To check without installing:

```bash
bash scripts/setup-macos.sh --check
```

On Windows, double-click `scripts\setup-windows.bat`, or from the project folder:

```bat
powershell -ExecutionPolicy Bypass -File scripts\setup-windows.ps1
```

To check without installing:

```bat
powershell -ExecutionPolicy Bypass -File scripts\setup-windows.ps1 -CheckOnly
```

The first Docker Desktop start can ask you to accept a license. On Windows, Docker also needs WSL 2. If the script asks for a restart or an Administrator window, do that and run the script again.

## Run with Docker

Levels 1–8 use the light stack. This command does not download or start a language model:

```bash
docker compose up --build -d
```

Levels 9 to 18 can be studied on that same stack. Ollama, LangChain, Level 14, Level 15, Level 16, Level 17 and Level 18 answer lessons then use a small practice model, so the code still runs. Level 12, Level 13, Level 14, Level 15 and Level 18 load the real `paraphrase-multilingual-MiniLM-L12-v2` embedding model from the runner image. Level 13 also uses FAISS, ChromaDB and in-memory Qdrant. Level 14 loads sample PDF, Word, CSV and text files, then retrieves with Chroma. Level 15 adds BM25, hybrid search, a cross-encoder reranker and `kb.txt` / `kb.csv`. Level 16 builds stateful workflows with LangGraph. Level 17 adds tool calling, `ToolNode`, read-only database tools and a practice REST tool. Level 18 puts retrieval, grading and retries inside a LangGraph workflow. To answer the Ollama, LangChain, Level 14, Level 15, Level 16, Level 17 and Level 18 lessons with a real local model, start the optional AI profile instead. The first start downloads the model and needs more memory:

```bash
docker compose --profile ai up --build -d
```

Open <http://localhost:5000> and create an account.

To stop the app and keep local accounts, saved code and notes:

```bash
docker compose down
```

If the AI profile is running, stop that too:

```bash
docker compose --profile ai down
```

`docker compose down` does not stop `ollama`, `ollama-setup` or `ollama-relay`. Those containers can leave `python-tutorials_sandbox` in use. If that warning appears, run `docker compose --profile ai down`.

`docker compose down -v` deletes the local database volume, so accounts on this computer are gone. `docker compose --profile ai down -v` also deletes the downloaded model. After the database volume is deleted, register again. Use the same username to restore lesson progress from the class sheet.

### Settings

Copy `.env.example` to `.env` next to `compose.yaml`, then edit the values. You can also set them in your shell.

```bash
cp .env.example .env
```

| Variable | Default | Purpose |
|----------|---------|---------|
| `APP_PORT` | `5000` | Port on `127.0.0.1` |
| `SECRET_KEY` | generated in the data volume | Signs session cookies |
| `ALLOW_REGISTRATION` | `true` | Set to `false` to close sign-ups |
| `ADMIN_USERNAME` | empty | Local username that receives the `admin` role |
| `SHEETS_SCRIPT_URL` | empty | Google Apps Script web app URL for class progress |
| `SHEETS_SECRET` | empty | Shared secret that the Apps Script checks |
| `OLLAMA_MODEL` | `qwen2.5:0.5b` | Model pulled by the `ai` profile |

After changing `.env`, restart the app:

```bash
docker compose up -d
```

If the AI profile is running, use `docker compose --profile ai up -d`.

## Shared class progress

Each learner still runs this project on their own computer. Passwords stay in the local SQLite database. When `SHEETS_SCRIPT_URL` and `SHEETS_SECRET` are set, the app sends progress to a Google Sheet: username, role, completed lessons, exercises passed, last activity, and one row per started lesson. Saved code and notes stay local.

If a learner deletes the project, moves to another computer, or registers again with the **same username**, the app reads that username’s lesson rows from the sheet and restores completed lessons, passed exercises and last visits. They choose a new local password. Saved code and notes from the old computer do not come back.

### Teacher setup

1. Create a Google Sheet.
2. Open **Extensions → Apps Script**, paste `docs/google-apps-script.js`, and save. If this script was already deployed, paste the latest file again and use **Deploy → Manage deployments → Edit → New version** so restore can read the **Lessons** tab.
3. In Apps Script, open **Project Settings → Script properties** and add `SHEETS_SECRET`. Use a long random value, for example `python-class-7f3k9`.
4. Click **Deploy → New deployment → Web app**. Set **Execute as** to **Me** and **Who has access** to **Anyone**. Copy the web app URL. It ends with `/exec`.
5. Put these values in the teacher `.env`:

```bash
ADMIN_USERNAME=your-teacher-username
SHEETS_SCRIPT_URL=https://script.google.com/macros/s/your-deployment-id/exec
SHEETS_SECRET=python-class-7f3k9
```

6. Restart with `docker compose up -d`. If the AI profile is running, use `docker compose --profile ai up -d`.
7. Register or log in with that admin username and open **Admin**. That page reads the **Users** and **Progress** tabs. The **Lessons** tab stores the per-lesson rows used to restore progress.
8. After updating an already deployed script, ask current students to log in once so their lesson rows are written to **Lessons**.

Give every student the same `SHEETS_SCRIPT_URL` and `SHEETS_SECRET`. Keep the secret private to the class.

### Student `.env`

A student copies `.env.example` to `.env` and sets only the two sheet values from the teacher:

```bash
ADMIN_USERNAME=
SHEETS_SCRIPT_URL=https://script.google.com/macros/s/your-deployment-id/exec
SHEETS_SECRET=python-class-7f3k9
```

Leave `ADMIN_USERNAME` empty. The student then starts the app, opens <http://localhost:5000>, and creates their own account. Their progress syncs to the class sheet after they log in, open a lesson, complete a lesson, or pass an exercise.

On another computer, or after `docker compose down -v`, the local account is gone. The student registers again with the **same username** and a new password. The class sheet must be reachable, and the teacher must be running the current Apps Script. The new account then shows the restored completed lessons, passed exercises and last visits. Saved code and notes from the old computer stay on that computer.

| Who | `ADMIN_USERNAME` | `SHEETS_SCRIPT_URL` | `SHEETS_SECRET` |
|-----|------------------|---------------------|-----------------|
| Teacher | their login username | class web app URL | class secret |
| Student | leave empty | same class web app URL | same class secret |

If the sheet is unreachable, the local app keeps working and retries the sync later. If **Admin** shows `unauthorized`, the `SHEETS_SECRET` in `.env` does not match the Apps Script script property. If it shows `Not Found`, copy the current `/exec` URL from **Deploy → Manage deployments**. If a student registers again and progress does not return, confirm they used the same username, the teacher deployed the current Apps Script, and that student had logged in once after that deploy so the **Lessons** tab had their rows.

## How code execution works

`compose.yaml` starts three services by default:

- `app` runs Flask behind gunicorn and stores SQLite in the `app-data` volume.
- `runner` executes learner code. It sits on an internal network with no internet access and no published port, and cannot see the database.
- `api-relay` is the runner's only route outside. It forwards requests to `jsonplaceholder.typicode.com` and nowhere else.

The `ai` profile adds `ollama`, a one-time model download, and `ollama-relay`. Ollama is published at `http://127.0.0.1:11434` so you can open `/api/version` in a browser or with curl. The `ollama` command itself runs inside the container: `docker compose --profile ai exec ollama ollama list`. Learner code still reaches the model only through the relay, and only with the configured model. Pulling or deleting models from a lesson stays blocked.

Each run gets a fresh temporary directory and runs as an unprivileged user. Limits are 5 seconds, 128 MB of memory, 16 processes and about 20 KB of output. Lessons that call a web API get 15 seconds. Lessons that chat with a model, encode embeddings or search a vector database get 90 seconds. Any leftover processes are killed afterwards. Runs are executed one at a time. See `runner/executor.py` and `compose.yaml` to adjust them.

The editor echoes supplied input after each `input()` prompt. Exercise checks hide prompt text, so any wording works.

This setup is meant for local use. The app is bound to `127.0.0.1` on purpose. Running untrusted code from the public internet needs stronger isolation, such as gVisor or a microVM.

## Adding lessons

Lessons live in `content/level_*.yaml`. Add a file such as `content/level_12.yaml` with the same structure, then rebuild with `docker compose up --build -d`. Lessons are matched by `slug` on startup, so edits keep existing progress.

```yaml
level:
  number: 9
  title: Further Topics
  description: Go beyond the basics.
tutorials:
  - slug: iterators
    number: 71
    title: Iterators
    summary: Iterators and generators
    minutes: 20
    explanation: ...   # Markdown
    technical: ...
    real_world: ...
    example_code: |
      print("hi")
    example_stdin: ""   # Optional, shows an input box
    expected_output: hi
    exercise:
      instructions: ...
      starter_code: ...
      sample_stdin: "5"
      solution: ...
      check: |          # Optional Python run after the learner's code
        assert isinstance(var("age"), int), "Convert age to an int."
      tests:
        - stdin: "5"
          expected_output: ...
```

Test cases accept `expected_output`, `pattern` (a regex for the whole output), `contains` and `feedback`. An exercise can hold up to six. Inside `check`, use `user` (the learner's variables), `var(name)` and `expect_var(name, value)`. Use `{}` for a test case that only runs `check`. `min_comments` requires a number of `#` comments.

Further options:

- `expect_call(name, args, expected)` calls a learner's function, and `expect_import("math")` confirms a module was imported.
- `requires` in an exercise lists constructs the code must use, such as `[for]` or `[nested_if]`. The full list is `CONSTRUCTS` in `app/checker.py`.
- `example_files` on a lesson and `files` in an exercise map paths like `shop/billing.py` to source code. These supporting files (`.py`, `.txt`, `.csv`, `.json`, `.log`, `.md`, `.cfg`, `.sql`, `.env`, `.env.example`, `.gitignore`, `.html`, `.yaml`, `Dockerfile`, `Modelfile`) are copied next to `main.py` for each run. A `name.sql` file also creates a SQLite database `name.db`.
- `helpers: [jsonplaceholder]` on a lesson loads a module from `runner/helpers` before each run. It sends `requests` calls for `https://jsonplaceholder.typicode.com` through the `api-relay` service, which forwards only to that host. When the service is unreachable, and in local tests, a bundled snapshot answers instead. These runs get up to 15 seconds. Register new helpers in `app/seed.py`.
- `helpers: [flask_lab]` skips `app.run()` and shows route errors as short tracebacks. Inside `check`, `from flask_lab import client` gives `client(user)` with `send`, `text`, `json`, `redirect` and `session`.
- `helpers: [containers]` provides parsers for Dockerfile and Compose files. Docker is never run.
- `example_edit` on a lesson and `edit` in an exercise let the learner edit another kind of file. `example_edit: {file: Dockerfile, driver: "..."}` saves the editor text under that name and runs the `driver` Python code as `main.py`. An optional `note` there is shown above the editor in place of the driver.
- `helpers: [git_lab]` provides a small practice version of Git. The real Git program is not installed.
- `helpers: [ollama_lab]` sends Ollama requests for `http://127.0.0.1:11434` through `ollama-relay` when the `ai` profile is running. Otherwise a practice model answers. The helper also provides `import ollama`, a small stand-in for the Python SDK, plus a practice command line and a Modelfile reader. Level 11 uses the same helper so `ChatOllama` reaches that model. These runs get up to 90 seconds. Checks should inspect `ollama_lab.calls`, because a real model's wording changes.
- `helpers: [embed_lab]` provides `from sentence_transformers import SentenceTransformer` for Level 12. The runner image includes `paraphrase-multilingual-MiniLM-L12-v2`, so lessons encode with that real 384-dimension model. Checks can inspect `embed_lab.loads` and `embed_lab.calls`. Host tests without the library still use a small 384-dimension stand-in.
- `helpers: [vector_lab]` loads with Level 13. The runner image includes FAISS, ChromaDB and the Qdrant client. Host tests without those packages use small stand-ins with the same lesson APIs.
- `helpers: [rag_lab]` loads with Level 14. It writes sample `procedures.pdf`, `procedures.docx`, `procedures.csv` and `procedures.txt` files into the run folder. The runner image includes pypdf, python-docx, LangChain text splitters, HuggingFace embeddings and Chroma. Host tests without those packages use small stand-ins with the same lesson APIs.
- `helpers: [adv_rag_lab]` loads with Level 15. It writes `kb.txt` and `kb.csv` for hybrid search, metadata filters and parent-child retrieval. The runner image includes `rank-bm25` and the `cross-encoder/ms-marco-MiniLM-L-6-v2` reranker. Host tests without those packages use small stand-ins with the same lesson APIs.
- `helpers: [graph_lab]` loads with Level 16, Level 17 and Level 18. The runner image includes LangGraph. Host tests without that package use a small stand-in with the same lesson APIs, including `ToolNode` and `tools_condition`.
- Supporting files may also be named `Modelfile`.
- Third-party packages available to learner code are listed in `runner/requirements.txt`. Level 11 uses `langchain-core` and `langchain-ollama`. Level 12 also has `sentence-transformers` in the runner image, plus the baked-in MiniLM model. Level 13 adds FAISS, ChromaDB and `qdrant-client` in the runner image. Level 14 adds pypdf, python-docx, `langchain-text-splitters`, `langchain-huggingface` and `langchain-chroma`. Level 15 adds `rank-bm25` and a baked-in cross-encoder. Level 16 adds `langgraph`. The first runner image build downloads the embedding and rerank models and needs extra disk and memory.
- `files` on a single test case replaces the exercise's files for that case, and `setup` on a test case runs before the shared `check`, typically to set expected values.
- More helpers inside `check`: `read_file(path)`, `query(db, sql)`, `cls(name, base)`, `make(name, *args)` and `expect_equal(label, actual, expected)`.

## API

All endpoints need a logged-in session. Writes need the `X-CSRF-Token` header, whose value is in each page's `<meta name="csrf-token">`.

| Method | Path | Body |
|--------|------|------|
| GET | `/api/tutorials` | |
| GET | `/api/tutorials/<slug>` | |
| PUT | `/api/tutorials/<slug>/completion` | `{"is_completed": true}` |
| PUT | `/api/tutorials/<slug>/draft` | `saved_code`, `saved_exercise_code` or `notes` |
| POST | `/api/run` | `{"code": "...", "stdin": "..."}`, optionally with `slug` and `part` (`example` or `exercise`) to load supporting files |
| POST | `/api/tutorials/<slug>/exercise/check` | `{"code": "..."}` |
| GET | `/api/progress` | |

## Tests

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
pytest
```

The tests run the executor locally. To verify isolation in the running container:

```bash
docker compose exec runner python selfcheck.py
```
