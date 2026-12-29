import executor
import pytest
from conftest import ROOT

from app import create_app
from app.checker import check_exercise, normalise, output_matches
from app.seed import load_content

LESSONS = [lesson for _, lessons in load_content(ROOT / "content") for lesson in lessons]
by_slug = pytest.mark.parametrize("lesson", LESSONS, ids=lambda lesson: lesson["slug"])


@pytest.fixture(scope="module")
def ctx(tmp_path_factory):
    app = create_app({"DATA_DIR": str(tmp_path_factory.mktemp("data")), "SECRET_KEY": "t",
                      "RUNNER_EXECUTOR": executor.execute})
    with app.app_context():
        yield


@by_slug
def test_example_output(lesson):
    result = executor.execute(lesson["example_code"], lesson.get("example_stdin", ""))
    assert result["status"] == "ok", result["stderr"]
    if lesson.get("expected_pattern"):
        test = {"pattern": lesson["expected_pattern"]}
        assert output_matches(lesson["expected_output"], test)
        assert output_matches(result["stdout"], test)
    else:
        assert normalise(result["stdout"]) == normalise(lesson["expected_output"])


@by_slug
def test_solution_passes_and_starter_fails(ctx, lesson):
    exercise = lesson["exercise"]
    assert len(exercise["tests"]) <= 6
    if any(t.get("stdin") for t in exercise["tests"]):
        assert len(exercise["tests"]) > 1 and exercise.get("sample_stdin")
    result = check_exercise(exercise, exercise["solution"])
    assert result["passed"], result
    assert not check_exercise(exercise, exercise.get("starter_code", ""))["passed"]
