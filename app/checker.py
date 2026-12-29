"""Grade exercise submissions against a lesson's test cases."""

import io
import re
import tokenize

from . import runner_client

CHECK_HELPERS = """
def var(name):
    assert name in user, f"Create a variable called '{name}'."
    return user[name]

def expect_var(name, value, kind=None):
    actual = var(name)
    kind = kind or type(value)
    assert type(actual) is kind, f"'{name}' should be of type {kind.__name__}, but it is {type(actual).__name__}."
    same = abs(actual - value) < 1e-6 if kind is float else actual == value
    assert same, f"'{name}' has the value {actual!r}, which is not what was expected."
"""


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


def _failure(message, **details):
    return {"passed": False, "message": message, "details": details}


def check_exercise(exercise, code):
    if not code.strip():
        return _failure("Write some code before checking your answer.")

    min_comments = exercise.get("min_comments", 0)
    if min_comments:
        found = count_comments(code)
        if found is not None and found < min_comments:
            return _failure(f"Add at least {min_comments} comments starting with #. Found {found}.")

    tests = exercise["tests"]
    check = exercise.get("check", "")
    jobs = [
        {"code": code, "stdin": test.get("stdin", ""), "mode": "check",
         "check": CHECK_HELPERS + check if check else ""}
        for test in tests
    ]
    results = runner_client.execute_batch(jobs)

    for number, (test, result) in enumerate(zip(tests, results), start=1):
        context = {"test": number, "total": len(tests)}
        if test.get("stdin"):
            context["stdin"] = test["stdin"]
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
