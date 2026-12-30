"""Child-process harness that applies limits and runs learner code.

This file runs inside the sandbox process. Arguments:
    harness.py <mode> <memory_mb> <max_procs> <cpu_seconds> <check_fd> [check_source]
"""

import builtins
import os
import sys
import traceback

mode = sys.argv[1]
memory_mb, max_procs, cpu_seconds, check_fd = (int(a) for a in sys.argv[2:6])
check_source = sys.argv[6] if len(sys.argv) > 6 else ""

try:
    import resource

    limit = memory_mb * 1024 * 1024

    def cap(kind, value):
        try:
            resource.setrlimit(kind, (value, value))
        except (ValueError, OSError):
            # macOS host tests cannot raise some limits the way Linux Docker can.
            if sys.platform != "darwin":
                raise

    cap(resource.RLIMIT_AS, limit)
    cap(resource.RLIMIT_CPU, cpu_seconds)
    # Embedding runs map large model files and open more descriptors.
    file_limit = 32 * 1024 * 1024 if memory_mb > 128 else 4 * 1024 * 1024
    fd_limit = 256 if memory_mb > 128 else 64
    cap(resource.RLIMIT_FSIZE, file_limit)
    cap(resource.RLIMIT_NOFILE, fd_limit)
    cap(resource.RLIMIT_CORE, 0)
    if max_procs:
        cap(resource.RLIMIT_NPROC, max_procs)
except ImportError:  # Windows, used only for local development
    pass


def report(message):
    if check_fd >= 0:
        os.write(check_fd, message.encode("utf-8", "replace")[:4000])
        os.close(check_fd)
    else:
        with open(os.environ["HARNESS_REPORT"], "w", encoding="utf-8") as f:
            f.write(message)


def learner_input(prompt=""):
    line = sys.__stdin__.readline()
    if mode == "live":
        # Echo the supplied value so output reads like an interactive session.
        sys.stdout.write(str(prompt))
    if not line:
        raise EOFError("The program asked for input, but no more input was provided.")
    value = line.rstrip("\r\n")
    if mode == "live":
        sys.stdout.write(value + "\n")
    return value


PROJECT_PREFIX = os.path.join(os.getcwd(), "")
TRIM_TRACEBACKS = False


def show_error(exc):
    tb = exc.__traceback__
    while tb is not None and tb.tb_frame.f_code.co_filename != "main.py":
        tb = tb.tb_next
    summary = traceback.TracebackException.from_exception(exc.with_traceback(tb))
    stack = [frame for frame in summary.stack if frame.filename != __file__]
    if TRIM_TRACEBACKS:
        # Hide framework internals so the learner sees their own lines.
        stack = [f for f in stack if f.filename == "main.py" or f.filename.startswith(PROJECT_PREFIX)] or stack
    summary.stack = traceback.StackSummary.from_list(stack)
    text = "".join(summary.format())
    # Show supporting files by their path inside the project.
    sys.stderr.write(text.replace(PROJECT_PREFIX, ""))


def prepare_databases():
    """Turn each sample .sql file into a SQLite database of the same name."""
    if not os.environ.pop("HARNESS_SQL", ""):
        return
    import sqlite3
    from pathlib import Path

    for script in Path(".").rglob("*.sql"):
        conn = sqlite3.connect(script.with_suffix(".db"))
        conn.executescript(script.read_text(encoding="utf-8"))
        conn.commit()
        conn.close()


def load_helpers():
    global TRIM_TRACEBACKS
    names = [n for n in os.environ.pop("HARNESS_HELPERS", "").split(",") if n]
    TRIM_TRACEBACKS = "flask_lab" in names
    if names:
        sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "helpers"))
        for name in names:
            __import__(name)


def main():
    with open("main.py", encoding="utf-8") as f:
        source = f.read()
    check_code = compile(check_source, "<check>", "exec") if check_source else None
    prepare_databases()

    builtins.input = learner_input
    sys.path.insert(0, os.getcwd())
    load_helpers()  # Helpers may read the run mode from sys.argv.
    sys.argv = ["main.py"]

    import types

    module = types.ModuleType("__main__")
    module.__file__ = "main.py"
    module.__builtins__ = builtins
    sys.modules["__main__"] = module
    namespace = module.__dict__

    try:
        exec(compile(source, "main.py", "exec"), namespace)
    except SystemExit as exc:
        if exc.code not in (None, 0):
            raise
    except BaseException as exc:
        sys.stdout.flush()
        show_error(exc)
        return 1

    sys.stdout.flush()
    if mode == "check":
        verdict = "ok"
        if check_code is not None:
            # Keep checker output out of the learner's stdout.
            real_stdout = sys.stdout
            sys.stdout = open(os.devnull, "w")
            try:
                scope = {"user": namespace}
                exec(check_code, scope)
            except AssertionError as exc:
                verdict = "fail:" + (str(exc) or "Your code does not meet the requirements yet.")
            except Exception as exc:
                verdict = f"fail:The checker could not inspect your code ({type(exc).__name__}: {exc})."
            finally:
                sys.stdout = real_stdout
        report(verdict)
    return 0


sys.exit(main())
