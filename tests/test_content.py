import executor
import pytest
from conftest import ROOT

from app import create_app
from app.checker import check_exercise, missing_construct, normalise, output_matches, prepare_run
from app.seed import load_content

LESSONS = [lesson for _, lessons in load_content(ROOT / "content") for lesson in lessons]
by_slug = pytest.mark.parametrize("lesson", LESSONS, ids=lambda lesson: lesson["slug"])


@pytest.fixture(scope="module")
def ctx(tmp_path_factory):
    app = create_app({"DATA_DIR": str(tmp_path_factory.mktemp("data")), "SECRET_KEY": "t",
                      "RUNNER_EXECUTOR": executor.execute})
    with app.app_context():
        yield


CHAIN = "if a:\n    pass\nelif b:\n    pass\nelse:\n    pass"
NESTED = "if a:\n    pass\nelse:\n    if b:\n        pass"


@pytest.mark.parametrize("code, name, ok", [
    ("try:\n    pass\nexcept E:\n    pass", "except", True),
    ("try:\n    pass\nexcept E:\n    pass", "finally", False),
    (CHAIN, "elif", True), (CHAIN, "nested_if", False),
    (NESTED, "elif", False), (NESTED, "nested_if", True),
    ("# for x in y\nprint('for')", "for", False),
    ("for a in b:\n    for c in d: pass", "nested_loop", True),
    ("for", "for", True),  # Syntax errors are left to the runner.
])
def test_construct_detection(code, name, ok):
    assert (missing_construct(code, [name]) is None) == ok


@by_slug
def test_example_output(lesson):
    code, files = prepare_run(lesson.get("example_edit"), lesson["example_code"],
                              lesson.get("example_files", {}))
    result = executor.execute(code, lesson.get("example_stdin", ""),
                              files=files, helpers=lesson.get("helpers"))
    assert result["status"] == "ok", result["stderr"]
    if lesson.get("expected_pattern"):
        test = {"pattern": lesson["expected_pattern"]}
        assert output_matches(lesson["expected_output"], test)
        assert output_matches(result["stdout"], test)
    else:
        assert normalise(result["stdout"]) == normalise(lesson["expected_output"])


@by_slug
def test_solution_passes_and_starter_fails(ctx, lesson):
    exercise = {**lesson["exercise"], "helpers": lesson.get("helpers", [])}
    assert len(exercise["tests"]) <= 6
    if any(t.get("stdin") for t in exercise["tests"]):
        assert len(exercise["tests"]) > 1 and exercise.get("sample_stdin")
    result = check_exercise(exercise, exercise["solution"])
    assert result["passed"], result
    assert not check_exercise(exercise, exercise.get("starter_code", ""))["passed"]
