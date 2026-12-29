import executor
import pytest


def test_success_and_unicode():
    result = executor.execute("print('hello ✓')")
    assert result["status"] == "ok" and result["stdout"] == "hello ✓\n"


@pytest.mark.parametrize("code, name", [("print(", "SyntaxError"), ("1/0", "ZeroDivisionError"),
                                        ("input()", "EOFError")])
def test_errors_hide_harness(code, name):
    result = executor.execute(code)
    assert result["status"] == "error"
    assert name in result["stderr"] and "harness.py" not in result["stderr"]


def test_supporting_files():
    files = {"pkg/__init__.py": "", "pkg/mod.py": "def boom():\n    return 1 / 0\n"}
    assert executor.execute("import pkg.mod\nprint('ok')", files=files)["stdout"] == "ok\n"
    err = executor.execute("from pkg.mod import boom\nboom()", files=files)["stderr"]
    assert 'File "pkg' in err and "ZeroDivisionError" in err
    data = {"in-box/a.1.csv": "x,y\n"}
    assert executor.execute("print(open('in-box/a.1.csv').read())", files=data)["stdout"].startswith("x,y")
    for name in ("../x.py", "/x.py", "main.py", "a/../../x.txt", "x.exe", ".env"):
        with pytest.raises(ValueError):
            executor.execute("", files={name: ""})


def test_infinite_loop_times_out():
    result = executor.execute("while True: pass", timeout=1)
    assert result["status"] == "timeout"


@pytest.mark.parametrize("code", ["while True: print('spam' * 20)", "print('x' * 100000)"])
def test_output_limit(code):
    result = executor.execute(code)
    assert result["status"] == "output_limit"
    assert len(result["stdout"]) <= executor.MAX_OUTPUT


def test_check_mode():
    result = executor.execute("a = int(input('A? '))\nprint(a)", "4", mode="check",
                              check="assert user['a'] == 5, 'needs five'")
    assert result["stdout"] == "4\n" and result["check_error"] == "needs five"
