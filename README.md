<h1 align="center">From Zero to Hero: AI Engineering</h1>
<p align="center"><strong>Learn Python by writing it. Build toward your first AI application.</strong></p>
<p align="center">
  <a href="#student-setup">Student setup</a> ·
  <a href="docs/tutorial.md">Course roadmap</a> ·
  <a href="#teacher-setup">Teacher setup</a>
</p>

<p align="center">
  <a href="docs/images/login.png"><img src="docs/images/login.png" width="58%" alt="Login page with a Python sample and a sign-in form"></a>
  <a href="docs/images/dashboard.png"><img src="docs/images/dashboard.png" width="38%" alt="Student dashboard showing the next lesson, progress, and Beginner, Intermediate, and Advanced groups"></a>
  <br>
  <sub>Login page (left) and student dashboard (right). Select either image for the full-size view.</sub>
</p>

## What you'll build

Start with Python basics, then work through 18 levels covering local language models, embeddings, document search, and AI agents. In Level 18, you'll build a multilingual assistant that retrieves documents and retries weak searches with LangGraph.

The app runs on your computer with Docker. In your browser, you can run examples, check exercises, save code and notes, and pick up where you left off. Teachers can optionally sync lesson progress to a shared Google Sheet.

## Student setup

Follow these steps in order. The first Docker build downloads packages and models, so keep your computer online until it finishes.

### 1. Get the project

If your teacher already gave you the project folder, open that folder and continue with step 2.

If GitHub Desktop is missing, install it from <https://desktop.github.com>. Then sign in, choose **File → Clone repository**, and clone:

`https://github.com/khoi01/2026-learning-ai-engineering.git`

Use the branch your teacher names. In this project, the current lessons are on `development`. After cloning, open the **Current Branch** menu and switch to that branch.

You can also clone from Terminal or PowerShell:

```bash
git clone -b development https://github.com/khoi01/2026-learning-ai-engineering.git
```

Keep the files in one folder. Every command below is run **from that project folder**, the folder that contains `compose.yaml`.

On a Mac, open Terminal and `cd` into the folder. On Windows, open PowerShell and `cd` into the folder. GitHub Desktop can also open the folder from **Repository → Open in Terminal** on a Mac, or **Repository → Open in Command Prompt** on Windows.

### 2. Install Git, GitHub Desktop and Docker Desktop

The setup script checks those tools and installs anything that is missing.

**Mac**

```bash
bash scripts/setup-macos.sh
```

To check without installing:

```bash
bash scripts/setup-macos.sh --check
```

**Windows**

Double-click `scripts\setup-windows.bat`, or run:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup-windows.ps1
```

To check without installing:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup-windows.ps1 -CheckOnly
```

The first Docker Desktop start can ask you to accept a license. On Windows, Docker also needs WSL 2. If the script asks for a restart or an Administrator window, do that and run the script again.

Wait until the script prints that the computer is ready.

### 3. Start Docker Desktop

Open Docker Desktop and wait until it says the engine is running. Leave it open while you study.

### 4. Create your `.env` file

This file holds local settings. Copy the example, then edit `.env` if your teacher asked you to.

**Mac or Linux**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**Windows Command Prompt**

```bat
copy .env.example .env
```

For a first start on your own computer, you can leave the default values. The app still runs.

If your class shares progress in Google Sheets, put the two values from your teacher in `.env` and leave `ADMIN_USERNAME` empty:

```bash
ADMIN_USERNAME=
SHEETS_SCRIPT_URL=https://script.google.com/macros/s/your-deployment-id/exec
SHEETS_SECRET=the-class-secret
```

Keep the secret private to the class. After you change `.env`, restart the app with the same start command you used in the next step.

### 5. Start the app

This is the normal student start. Chat lessons then use the practice model:

```bash
docker compose up --build -d
```

The first build downloads Python packages and two embedding models. That can take several minutes and needs extra disk space and memory. Later starts are faster.

When the command finishes, check that the containers are up:

```bash
docker compose ps
```

`app` and `runner` should show as healthy. Then open:

<http://localhost:5000>

If the page is still loading, wait a few seconds and refresh.

### 6. Create an account and open a lesson

1. Click **Create an account**.
2. Choose a username with 3–32 letters, numbers, `.`, `_` or `-`.
3. Use a password of at least 8 characters.
4. On the dashboard, click **Start lesson**.

The dashboard groups start closed. Open **Beginner** first, then one level at a time. Run the example, then complete the exercise. Your code and notes save automatically.

Use the **same username** every time you register again. That is how class progress can come back later.

### 7. Stop, start again, and update

Stop the app and keep your account, saved code and notes:

```bash
docker compose down
```

Start it again later, with Docker Desktop already running:

```bash
docker compose up -d
```

After you pull new lessons on `development` in GitHub Desktop, rebuild:

```bash
docker compose up --build -d
```

`docker compose down -v` deletes the local database. Accounts on this computer are then gone. Register again with the same username if class progress is configured.

### 8. Optional: real local chat model

Levels 1–8 use the light stack. Levels 9–18 also run on that stack: chat lessons use a small practice model, so the code still runs.

Start the real local model only when you want it. The first start downloads `qwen2.5:0.5b` and needs more memory:

```bash
docker compose --profile ai up --build -d
```

Then open <http://localhost:5000> as usual.

Stop the AI profile with:

```bash
docker compose --profile ai down
```

`docker compose down` leaves `ollama`, `ollama-setup` and `ollama-relay` running. If Docker says `python-tutorials_sandbox` is still in use, run `docker compose --profile ai down`.

`docker compose --profile ai down -v` also deletes the downloaded model.

### 9. Class progress

Each learner still runs this project on their own computer. Passwords stay in the local database.

When `SHEETS_SCRIPT_URL` and `SHEETS_SECRET` are set, the app sends progress to the class sheet after you log in, open a lesson, complete a lesson, or pass an exercise. Saved code and notes stay on your computer.

If you delete the project, move to another computer, or run `docker compose down -v`, register again with the **same username** and a new password. The class sheet must be reachable. Completed lessons, passed exercises and last visits come back. Saved code and notes from the old computer stay on that computer.

If you register again and the old progress is missing, check that the username matches, the teacher deployed the current Apps Script, and you logged in once after that deploy.

### 10. If something goes wrong

| What you see | What to do |
|--------------|------------|
| `docker` is missing, or Docker cannot connect | Open Docker Desktop, wait until it is running, then run the setup script again. |
| The setup script asks for a restart | Restart the computer, open Docker Desktop, then run the setup script again. |
| `port is already allocated` on `5000` | Another program is using that port. Set `APP_PORT=5001` in `.env`, restart, and open <http://localhost:5001>. |
| `port is already allocated` on `11434` | Another Ollama is using that port. Stop the other Ollama, then start the AI profile again. |
| <http://localhost:5000> stays blank or fails to load | Run `docker compose ps`. Wait until `app` is healthy, then refresh. If you changed `APP_PORT`, use that port. |
| `python-tutorials_sandbox` is still in use | Run `docker compose --profile ai down`, then start again. |
| The first build is slow or stops | Keep Docker Desktop open, stay online, and run `docker compose up --build -d` again. |
| You changed `.env` and the app still uses the old values | Restart with `docker compose up -d`. If the AI profile is running, use `docker compose --profile ai up -d`. |

## Teacher setup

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

| Who | `ADMIN_USERNAME` | `SHEETS_SCRIPT_URL` | `SHEETS_SECRET` |
|-----|------------------|---------------------|-----------------|
| Teacher | their login username | class web app URL | class secret |
| Student | leave empty | same class web app URL | same class secret |

If the sheet is unreachable, the local app keeps working and retries the sync later. If **Admin** shows `unauthorized`, the `SHEETS_SECRET` in `.env` does not match the Apps Script script property. If it shows `Not Found`, copy the current `/exec` URL from **Deploy → Manage deployments**.

## Settings

Copy `.env.example` to `.env` next to `compose.yaml`, then edit the values. You can also set them in your shell.

| Variable | Default | Purpose |
|----------|---------|---------|
| `APP_PORT` | `5000` | Port on `127.0.0.1` |
| `SECRET_KEY` | generated in the data volume | Signs session cookies |
| `ALLOW_REGISTRATION` | `true` | Set to `false` to close sign-ups |
| `ADMIN_USERNAME` | empty | Local username that receives the `admin` role |
| `SHEETS_SCRIPT_URL` | empty | Google Apps Script web app URL for class progress |
| `SHEETS_SECRET` | empty | Shared secret that the Apps Script checks |
| `OLLAMA_MODEL` | `qwen2.5:0.5b` | Model pulled by the `ai` profile |

## How code execution works

`compose.yaml` starts three services by default:

- `app` runs Flask behind gunicorn and stores SQLite in the `app-data` volume.
- `runner` executes learner code. It sits on an internal network with no internet access and no published port, and cannot see the database.
- `api-relay` is the runner's only route outside. It forwards requests to `jsonplaceholder.typicode.com` and nowhere else.

The `ai` profile adds `ollama`, a one-time model download, and `ollama-relay`. Ollama is published at `http://127.0.0.1:11434` so you can open `/api/version` in a browser or with curl. The `ollama` command itself runs inside the container: `docker compose --profile ai exec ollama ollama list`. Learner code still reaches the model only through the relay, and only with the configured model. Pulling or deleting models from a lesson stays blocked.

Each run gets a fresh temporary directory and runs as an unprivileged user. Limits are 5 seconds, 128 MB of memory, 16 processes and about 20 KB of output. Lessons that call a web API get 15 seconds. Lessons that chat with a model, encode embeddings or search a vector database get 90 seconds. Any leftover processes are killed afterwards. Runs are executed one at a time. See `runner/executor.py` and `compose.yaml` to adjust them.

The editor echoes supplied input after each `input()` prompt. Exercise checks hide prompt text, so any wording works.

This setup is meant for local use. The app is bound to `127.0.0.1` on purpose. Running untrusted code from the public internet needs stronger isolation, such as gVisor or a microVM.

Levels 9 to 18 can be studied on the light stack. Level 12, Level 13, Level 14, Level 15 and Level 18 load the real `paraphrase-multilingual-MiniLM-L12-v2` embedding model from the runner image. Level 13 also uses FAISS, ChromaDB and in-memory Qdrant. Level 14 loads sample PDF, Word, CSV and text files, then retrieves with Chroma. Level 15 adds BM25, hybrid search, a cross-encoder reranker and `kb.txt` / `kb.csv`. Level 16 builds stateful workflows with LangGraph. Level 17 adds tool calling, `ToolNode`, read-only database tools and a practice REST tool. Level 18 puts retrieval, grading and retries inside a LangGraph workflow.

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
