"""Grade exercise submissions against a lesson's test cases."""

import ast
import io
import re
import tokenize

from . import runner_client

CHECK_HELPERS = """
def var(name):
    assert name in user, f"Create a variable called '{name}'."
    return user[name]

def _same(actual, expected):
    if isinstance(expected, float) and isinstance(actual, (int, float)) and not isinstance(actual, bool):
        return abs(actual - expected) < 1e-6
    return actual == expected

def expect_var(name, value, kind=None):
    actual = var(name)
    kind = kind or type(value)
    assert type(actual) is kind, f"'{name}' should be of type {kind.__name__}, but it is {type(actual).__name__}."
    assert _same(actual, value), f"'{name}' has the value {actual!r}, which is not what was expected."

def func(name):
    f = user.get(name)
    assert callable(f), f"Define a function called '{name}'."
    return f

def expect_call(name, args, expected, **kwargs):
    f = func(name)
    args = tuple(args)
    shown = ", ".join([repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()])
    try:
        actual = f(*args, **kwargs)
    except Exception as exc:
        raise AssertionError(f"{name}({shown}) failed with {type(exc).__name__}: {exc}")
    assert actual is not None or expected is None, f"{name}() should return a value with 'return'."
    assert _same(actual, expected), f"{name}({shown}) returned {actual!r}, expected {expected!r}."
    return actual

def expect_import(module_name):
    import sys, types
    module = sys.modules.get(module_name)
    ok = False
    if module is not None:
        for value in list(user.values()):
            if value is module or getattr(value, "__module__", None) == module_name:
                ok = True
            elif isinstance(value, types.ModuleType) and value.__name__.startswith(module_name + "."):
                ok = True
            elif any(value is v for k, v in vars(module).items() if not k.startswith("__")):
                ok = True
    assert ok, f"Import '{module_name}' in main.py."

def read_file(path):
    import os
    assert os.path.isfile(path), f"Expected your code to create '{path}'."
    with open(path, encoding="utf-8") as f:
        return f.read()

def cls(name, base=None):
    c = user.get(name)
    assert isinstance(c, type), f"Define a class called '{name}'."
    if base is not None:
        parent = cls(base) if isinstance(base, str) else base
        assert issubclass(c, parent), f"'{name}' should inherit from '{parent.__name__}'."
    return c

def make(name, *args):
    c = cls(name)
    try:
        return c(*args)
    except Exception as exc:
        shown = ", ".join(repr(a) for a in args)
        raise AssertionError(f"{name}({shown}) failed with {type(exc).__name__}: {exc}")

def query(db, sql):
    import os, sqlite3
    assert os.path.isfile(db), f"Expected a database file called '{db}'."
    conn = sqlite3.connect(db)
    try:
        return conn.execute(sql).fetchall()
    except sqlite3.Error as exc:
        raise AssertionError(f"Could not read '{db}': {exc}")
    finally:
        conn.close()

def expect_equal(label, actual, expected):
    assert _same(actual, expected), f"{label} gave {actual!r}, expected {expected!r}."
"""

LOOPS = (ast.For, ast.While)


def _has(*node_types):
    return lambda tree: any(isinstance(n, node_types) for n in ast.walk(tree))


def _nested(outer_types, inner_types):
    def check(tree):
        for outer in ast.walk(tree):
            if isinstance(outer, outer_types):
                # Comparing indentation keeps an elif chain from counting as nesting.
                if any(isinstance(n, inner_types) and n.lineno > outer.lineno
                       and n.col_offset > outer.col_offset for n in ast.walk(outer)):
                    return True
        return False
    return check


def _elif(tree):
    return any(isinstance(n, ast.If) and len(n.orelse) == 1 and isinstance(n.orelse[0], ast.If)
               and n.orelse[0].col_offset == n.col_offset for n in ast.walk(tree))


def _calls(*names):
    def check(tree):
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                called = n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", None)
                if called in names:
                    return True
        return False
    return check


def _try_part(attr):
    return lambda tree: any(isinstance(n, ast.Try) and getattr(n, attr) for n in ast.walk(tree))


CONSTRUCTS = {
    "if": (_has(ast.If, ast.IfExp), "Use an if statement in your answer."),
    "elif": (_elif, "Use at least one elif branch."),
    "nested_if": (_nested(ast.If, ast.If), "Put one if statement inside another if or else block."),
    "for": (_has(ast.For), "Use a for loop in your answer."),
    "while": (_has(ast.While), "Use a while loop in your answer."),
    "break": (_has(ast.Break), "Use break to leave the loop."),
    "continue": (_has(ast.Continue), "Use continue to skip a round of the loop."),
    "nested_loop": (_nested(LOOPS, LOOPS), "Put one loop inside another loop."),
    "comprehension": (_has(ast.ListComp), "Use a list comprehension in your answer."),
    "sort": (_calls("sort", "sorted"), "Use sort() or sorted()."),
    "def": (_has(ast.FunctionDef), "Define a function with def."),
    "lambda": (_has(ast.Lambda), "Use a lambda in your answer."),
    "import": (_has(ast.Import, ast.ImportFrom), "Use an import statement."),
    "except": (_try_part("handlers"), "Handle errors with try and except."),
    "finally": (_try_part("finalbody"), "Add a finally block to your try statement."),
    "class": (_has(ast.ClassDef), "Define a class with the class keyword."),
}


def normalise(text):
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").strip().split("\n")]
    return "\n".join(lines)


def output_matches(actual, test):
    if "expected_output" in test and normalise(actual) != normalise(str(test["expected_output"])):
        return False
    if "pattern" in test and not re.fullmatch(test["pattern"], normalise(actual)):
        return False
    return all(part in actual for part in test.get("contains", []))


def count_comments(code):
    try:
        return sum(1 for tok in tokenize.generate_tokens(io.StringIO(code).readline)
                   if tok.type == tokenize.COMMENT)
    except (tokenize.TokenError, SyntaxError):
        return None  # Let the runner report the syntax error.


def missing_construct(code, requires):
    if not requires:
        return None
    try:
        tree = ast.parse(code)
        for name in requires:
            present, message = CONSTRUCTS[name]
            if not present(tree):
                return message
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return None  # Let the runner report the problem.
    return None


def _failure(message, **details):
    return {"passed": False, "message": message, "details": details}


def prepare_run(edit, code, files):
    """Return (python_code, files) for a run.

    When the learner edits another kind of file, that file is saved under its
    own name and the lesson's trusted driver runs as main.py.
    """
    files = {k: v or "" for k, v in files.items()}
    if not edit:
        return code, files
    return edit["driver"], {**files, edit["file"]: code}


def check_exercise(exercise, code):
    if not code.strip():
        return _failure("Write some code before checking your answer.")

    min_comments = exercise.get("min_comments", 0)
    if min_comments:
        found = count_comments(code)
        if found is not None and found < min_comments:
            return _failure(f"Add at least {min_comments} comments starting with #. Found {found}.")

    missing = missing_construct(code, exercise.get("requires", []))
    if missing:
        return _failure(missing)

    tests = exercise["tests"]
    check = exercise.get("check", "")
    files = exercise.get("files", {})
    edit = exercise.get("edit")
    jobs = []
    for test in tests:
        # A test case can set up values for the shared check and replace the files.
        source = "\n".join(part for part in (test.get("setup", ""), check) if part)
        program, run_files = prepare_run(edit, code, test.get("files", files))
        jobs.append({"code": program, "stdin": str(test.get("stdin", "")), "mode": "check",
                     "check": CHECK_HELPERS + source if source else "",
                     "files": run_files,
                     "helpers": exercise.get("helpers", [])})
    results = runner_client.execute_batch(jobs)

    for number, (test, result) in enumerate(zip(tests, results), start=1):
        context = {"test": number, "total": len(tests)}
        if test.get("stdin"):
            context["stdin"] = str(test["stdin"])
        if test.get("files") and test["files"] != files:
            context["files"] = "\n\n".join(
                f"--- {name} ---\n{(text or '').rstrip()}" for name, text in test["files"].items())
        if result["status"] != "ok":
            return _failure("Your code stopped with an error.", output=result["stdout"],
                            error=result["stderr"], **context)
        if result.get("check_error"):
            return _failure(result["check_error"], **context)
        if not output_matches(result["stdout"], test):
            return _failure(
                test.get("feedback") or exercise.get("feedback") or "The output does not match yet.",
                output=result["stdout"],
                expected=test.get("expected_output", test.get("expected_hint")),
                **context,
            )

    passed = f"All {len(tests)} tests passed." if len(tests) > 1 else "Your answer is correct."
    return {"passed": True, "message": passed, "details": {}}
