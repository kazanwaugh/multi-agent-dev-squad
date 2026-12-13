from src.sandbox import run_tests

GOOD = "def add(a, b):\n    return a + b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"


def test_success_is_actual_subprocess_exit_code():
    result = run_tests(GOOD, TESTS)
    assert result.exit_code == 0
    assert result.passed
    assert "1 passed" in result.stdout


def test_failure_has_assertion_context():
    result = run_tests(GOOD, TESTS.replace("== 5", "== 6"))
    assert result.exit_code == 1
    assert not result.passed
    assert "assert 5 == 6" in result.stdout


def test_hangs_are_killed():
    result = run_tests(GOOD, "def test_loop():\n    while True:\n        pass\n    assert False\n", timeout=1)
    assert result.timed_out
    assert result.exit_code == 124


def test_disallowed_import_is_rejected_before_execution():
    result = run_tests("import os\n", TESTS)
    assert result.exit_code == 2
    assert "Code audit rejected" in result.stderr


def test_cleans_temporary_paths_from_failure_report():
    result = run_tests(GOOD, TESTS.replace("== 5", "== 6"))
    assert "/tmp/" not in result.stdout + result.stderr


def test_skipped_test_cannot_be_counted_as_a_green_suite():
    suite = "import pytest\n" + TESTS + '\n@pytest.mark.skip(reason="demo")\ndef test_skipped():\n    assert False\n'
    result = run_tests(GOOD, suite)
    assert result.exit_code == 1
    assert "requires every collected test" in result.stdout
