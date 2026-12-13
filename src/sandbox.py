import ast
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

from .schemas import Execution

TIMEOUT_SECONDS = 10
ALLOWED_MODULES = frozenset({
    "collections", "concurrent.futures", "dataclasses", "decimal", "enum", "fractions",
    "functools", "heapq", "itertools", "math", "operator", "pytest", "random", "re",
    "solution", "statistics", "threading", "time", "typing",
})
BLOCKED_NAMES = frozenset({
    "breakpoint", "compile", "delattr", "eval", "exec", "getattr", "globals", "help",
    "input", "locals", "open", "setattr", "vars",
})


def audit_code(source: str, *, test: bool) -> None:
    """Reject obvious out-of-scope code. The Docker worker is the isolation boundary."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = ([alias.name for alias in node.names] if isinstance(node, ast.Import)
                     else [node.module] if not node.level else [None])
            allowed = ALLOWED_MODULES if test else ALLOWED_MODULES - {"pytest", "solution"}
            if any(name not in allowed for name in names):
                raise ValueError("Import outside the allowed algorithm modules")
        if isinstance(node, ast.Name) and (node.id in BLOCKED_NAMES or node.id.startswith("__")):
            raise ValueError("Unsafe interpreter name")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ValueError("Private attribute access is outside the supported subset")
        if test and isinstance(node, ast.FunctionDef) and node.name.startswith("pytest_"):
            raise ValueError("Custom pytest hooks are outside the supported subset")
    if test and not any(isinstance(node, ast.Assert) for node in ast.walk(tree)):
        raise ValueError("The test suite must contain at least one assertion")


def run_tests(solution: str, tests: str, *, timeout: float = TIMEOUT_SECONDS) -> Execution:
    try:
        audit_code(solution, test=False)
        audit_code(tests, test=True)
    except (ValueError, SyntaxError) as exc:
        return Execution(exit_code=2, stdout="", stderr=f"Code audit rejected artifact: {exc}")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        (work / "solution.py").write_text(solution, encoding="utf-8")
        (work / "test_solution.py").write_text(tests, encoding="utf-8")
        env = {
            "PATH": os.defpath, "HOME": folder, "TMPDIR": folder, "PYTHONUTF8": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONDONTWRITEBYTECODE": "1",
        }
        script = Path(__file__).with_name("sandbox_child.py")
        with (work / "stdout").open("w+b") as stdout, (work / "stderr").open("w+b") as stderr:
            process = subprocess.Popen(
                [sys.executable, str(script), folder], cwd=work, env=env, shell=False,
                stdout=stdout, stderr=stderr, start_new_session=True,
            )
            timed_out = False
            try:
                process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
            stdout.seek(0)
            stderr.seek(0)
            return Execution(
                exit_code=124 if timed_out else process.returncode,
                stdout=stdout.read(12000).decode(errors="replace").replace(folder, "<sandbox>"),
                stderr=stderr.read(12000).decode(errors="replace").replace(folder, "<sandbox>"),
                timed_out=timed_out,
            )
