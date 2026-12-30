"""Run untrusted Python code in a limited subprocess."""

import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HARNESS = str(Path(__file__).with_name("harness.py"))
IS_POSIX = os.name == "posix"
FILE_RE = re.compile(r"(\w[\w-]*/)*(\.env|\.env\.example|\.gitignore|Dockerfile|Modelfile|[\w-][\w.-]*\.(py|txt|csv|json|log|md|sql|cfg|html|yaml))")
HELPERS_DIR = Path(HARNESS).with_name("helpers")

TIMEOUT = float(os.environ.get("RUNNER_TIMEOUT", "5"))
MEMORY_MB = int(os.environ.get("RUNNER_MEMORY_MB", "128"))
MAX_OUTPUT = int(os.environ.get("RUNNER_MAX_OUTPUT", "20000"))
MAX_PROCS = int(os.environ.get("RUNNER_MAX_PROCS", "16"))
WORKDIR = os.environ.get("RUNNER_WORKDIR") or None
NETWORK_TIMEOUT = float(os.environ.get("RUNNER_NETWORK_TIMEOUT", "15"))
MODEL_TIMEOUT = float(os.environ.get("RUNNER_MODEL_TIMEOUT", "90"))
EMBED_MEMORY_MB = int(os.environ.get("RUNNER_EMBED_MEMORY_MB", "4096"))
EMBED_MAX_PROCS = int(os.environ.get("RUNNER_EMBED_MAX_PROCS", "64"))
API_RELAY_URL = os.environ.get("API_RELAY_URL", "")
OLLAMA_RELAY_URL = os.environ.get("OLLAMA_RELAY_URL", "")
SANDBOX_UID = int(os.environ.get("RUNNER_UID", "20000"))

# Executions share one sandbox user, so they run one at a time.
_lock = threading.Lock()


def isolated():
    return IS_POSIX and os.geteuid() == 0


def _kill_sandbox_processes():
    """Kill every process owned by the sandbox user, including daemonised ones."""
    for _ in range(20):
        pid = os.fork()
        if pid == 0:
            # Only async-signal-safe style calls here: no exec, no imports.
            status = 0
            try:
                os.setgroups([])
                os.setgid(SANDBOX_UID)
                os.setuid(SANDBOX_UID)
                try:
                    os.kill(-1, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            except BaseException:
                status = 1
            os._exit(status)
        _, status = os.waitpid(pid, 0)
        if status != 0:
            raise RuntimeError("Could not clean up sandbox processes")
        if not _sandbox_processes_alive():
            return
        time.sleep(0.02)
    raise RuntimeError("Sandbox processes survived cleanup")


def _sandbox_processes_alive():
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/status") as f:
                fields = dict(line.split(":", 1) for line in f if ":" in line)
        except OSError:
            continue
        if fields["State"].split()[0] in ("Z", "X"):
            continue
        if int(fields["Uid"].split()[0]) == SANDBOX_UID:
            return True
    return False


def _remove_tree(path):
    for root, dirs, _files in os.walk(path):
        for d in dirs:
            full = os.path.join(root, d)
            if not os.path.islink(full):
                os.chmod(full, 0o700)
    shutil.rmtree(path, ignore_errors=True)


def _clean_leftovers(base):
    for name in os.listdir(base):
        full = os.path.join(base, name)
        if os.path.isdir(full) and not os.path.islink(full):
            os.chmod(full, 0o700)
            _remove_tree(full)
        else:
            os.unlink(full)


class _Collector(threading.Thread):
    def __init__(self, stream, budget):
        super().__init__(daemon=True)
        self.stream, self.budget = stream, budget
        self.chunks = []

    def run(self):
        try:
            while True:
                data = self.stream.read1(4096)
                if not data:
                    break
                with self.budget["lock"]:
                    room = MAX_OUTPUT - self.budget["used"]
                    self.chunks.append(data[:max(room, 0)])
                    self.budget["used"] += len(data)
                    if self.budget["used"] > MAX_OUTPUT:
                        self.budget["overflow"].set()
                        break
        except (OSError, ValueError):
            pass

    def text(self):
        return b"".join(self.chunks).decode("utf-8", "replace").replace("\r\n", "\n")


def _feed(stream, data):
    try:
        stream.write(data)
    except (OSError, ValueError):
        pass
    finally:
        try:
            stream.close()
        except (OSError, ValueError):
            pass


def _read_fd(fd):
    chunks = []
    while True:
        data = os.read(fd, 8192)
        if not data:
            return b"".join(chunks)
        chunks.append(data)
        if sum(map(len, chunks)) > 8192:
            return b"".join(chunks)


def execute(code, stdin="", mode="live", check="", timeout=None, files=None, helpers=None):
    files = files or {}
    helpers = helpers or []
    # Lessons that call a web API or a local model get extra time.
    if timeout is None and (
        "ollama_lab" in helpers
        or "embed_lab" in helpers
        or "vector_lab" in helpers
        or "rag_lab" in helpers
        or "adv_rag_lab" in helpers
    ):
        timeout = max(TIMEOUT, MODEL_TIMEOUT)
    elif timeout is None and "jsonplaceholder" in helpers:
        timeout = max(TIMEOUT, NETWORK_TIMEOUT)
    elif timeout is None:
        timeout = TIMEOUT
    memory_mb = MEMORY_MB
    max_procs = MAX_PROCS
    if "embed_lab" in helpers or "vector_lab" in helpers or "rag_lab" in helpers or "adv_rag_lab" in helpers:
        memory_mb = max(MEMORY_MB, EMBED_MEMORY_MB)
        max_procs = max(MAX_PROCS, EMBED_MAX_PROCS)
    for name in helpers:
        if not re.fullmatch(r"\w+", name) or not (HELPERS_DIR / f"{name}.py").exists():
            raise ValueError(f"Unknown helper: {name}")
    for name in files:
        if not FILE_RE.fullmatch(name) or name == "main.py":
            raise ValueError(f"Invalid supporting file: {name}")
    if stdin and not stdin.endswith("\n"):
        stdin += "\n"
    with _lock:
        return _execute(code, stdin, mode, check, timeout, files, helpers, memory_mb, max_procs)


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _execute(code, stdin, mode, check, timeout, files, helpers, memory_mb=MEMORY_MB, max_procs=MAX_PROCS):
    drop = isolated()
    base = tempfile.mkdtemp(prefix="run-", dir=WORKDIR)
    workdir = os.path.join(base, "work")
    os.mkdir(workdir)
    _write(os.path.join(workdir, "main.py"), code)
    for name, text in files.items():
        path = os.path.join(workdir, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        _write(path, text)

    env = {"HOME": workdir, "TMPDIR": workdir, "LANG": "C.UTF-8", "PATH": os.defpath}
    if helpers:
        env["HARNESS_HELPERS"] = ",".join(helpers)
        if API_RELAY_URL:
            env["API_RELAY_URL"] = API_RELAY_URL
        if OLLAMA_RELAY_URL:
            env["OLLAMA_RELAY_URL"] = OLLAMA_RELAY_URL
        if "embed_lab" in helpers or "vector_lab" in helpers or "rag_lab" in helpers or "adv_rag_lab" in helpers:
            env["HF_HOME"] = os.environ.get("HF_HOME", "/opt/huggingface")
            env["SENTENCE_TRANSFORMERS_HOME"] = os.environ.get(
                "SENTENCE_TRANSFORMERS_HOME", env["HF_HOME"]
            )
            env["HF_HUB_OFFLINE"] = os.environ.get("HF_HUB_OFFLINE", "1")
            env["TRANSFORMERS_OFFLINE"] = os.environ.get("TRANSFORMERS_OFFLINE", "1")
            env["TOKENIZERS_PARALLELISM"] = "false"
            env["OMP_NUM_THREADS"] = "1"
            env["JOBLIB_MULTIPROCESSING"] = "0"
            env["LOKY_MAX_CPU_COUNT"] = "1"
            env["ANONYMIZED_TELEMETRY"] = "False"
            env["CHROMA_TELEMETRY"] = "False"
    if any(name.endswith(".sql") for name in files):
        env["HARNESS_SQL"] = "1"
    extra = {}
    read_fd = write_fd = -1
    report_path = base + ".report"

    if IS_POSIX:
        read_fd, write_fd = os.pipe()
        extra.update(start_new_session=True, pass_fds=(write_fd,))
    else:
        env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", r"C:\Windows")
        env["TEMP"] = env["TMP"] = workdir
        env["HARNESS_REPORT"] = report_path

    if drop:
        os.chmod(base, 0o711)
        os.chown(workdir, SANDBOX_UID, SANDBOX_UID)
        for root, dirs, names in os.walk(workdir):
            for entry in dirs + names:
                os.chown(os.path.join(root, entry), SANDBOX_UID, SANDBOX_UID)
        extra.update(user=SANDBOX_UID, group=SANDBOX_UID, extra_groups=[])

    cmd = [
        sys.executable, "-I", "-u", "-B", "-X", "utf8", HARNESS, mode,
        str(memory_mb), str(max_procs if drop else 0),
        str(math.ceil(timeout) + 1), str(write_fd),
    ]
    if check:
        cmd.append(check)

    started = time.monotonic()
    verdict = ""
    try:
        proc = subprocess.Popen(
            cmd, cwd=workdir, env=env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, **extra,
        )
        if write_fd >= 0:
            os.close(write_fd)
            write_fd = -1

        budget = {"lock": threading.Lock(), "used": 0, "overflow": threading.Event()}
        out = _Collector(proc.stdout, budget)
        err = _Collector(proc.stderr, budget)
        feeder = threading.Thread(target=_feed, args=(proc.stdin, stdin.encode()), daemon=True)
        for t in (feeder, out, err):
            t.start()

        timed_out = False
        deadline = started + timeout
        while proc.poll() is None:
            if budget["overflow"].wait(0.01):
                break
            if time.monotonic() > deadline:
                timed_out = True
                break

        if proc.returncode is None:
            if IS_POSIX:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
            else:
                proc.kill()
        proc.wait()
        if drop:
            _kill_sandbox_processes()

        for t in (out, err, feeder):
            t.join(1)
        for t in (out, err):
            if not t.is_alive():
                t.stream.close()
        duration = int((time.monotonic() - started) * 1000)

        if IS_POSIX:
            os.set_blocking(read_fd, False)
            try:
                verdict = _read_fd(read_fd).decode("utf-8", "replace")
            except BlockingIOError:
                verdict = ""
        elif os.path.exists(report_path):
            verdict = Path(report_path).read_text(encoding="utf-8")
            os.unlink(report_path)

        stdout, stderr = out.text(), err.text()
        if budget["overflow"].is_set():
            status = "output_limit"
            stderr += f"\nStopped: the program printed more than {MAX_OUTPUT} bytes."
        elif timed_out:
            status = "timeout"
            stderr += f"\nStopped: the program ran longer than {timeout:g} seconds."
        elif proc.returncode != 0:
            status = "error"
            if not stderr:
                stderr = "The program was stopped, possibly for using too much memory or CPU."
        elif mode == "check" and not verdict:
            status = "error"
            stderr += "\nThe program ended before the checker could run. Avoid os._exit()."
        else:
            status = "ok"

        return {
            "status": status,
            "stdout": stdout,
            "stderr": stderr.strip("\n") if status in ("timeout", "output_limit") else stderr,
            "exit_code": proc.returncode,
            "duration_ms": duration,
            "check_error": verdict[5:] if verdict.startswith("fail:") else None,
        }
    finally:
        for fd in (read_fd, write_fd):
            if fd >= 0:
                os.close(fd)
        if drop and WORKDIR:
            _clean_leftovers(WORKDIR)
        else:
            shutil.rmtree(base, ignore_errors=True)
