import asyncio
import re

from ..demo import ACCEPTANCE
from ..provider import Provider
from ..sandbox import run_tests
from ..schemas import Acceptance, CodeArtifact, Execution, QAReport, SpecArtifact


class ReviewerAgent:
    async def prepare(self, spec: SpecArtifact, provider: Provider | None) -> str:
        if not provider:
            return ACCEPTANCE
        item = await provider.artifact(
            "You are the independent QA Agent. Generate pytest acceptance tests from the spec alone. "
            "Import solution and include deterministic assertions for the main requirements and edge cases. "
            "Use pure Python, pytest, and algorithmic standard library modules only.",
            {"spec": spec.model_dump()},
            Acceptance,
        )
        return item.test_code

    async def review(self, code: CodeArtifact, acceptance: str, runner) -> QAReport:
        primary = await runner(code.implementation_code, code.test_code)
        independent = await runner(code.implementation_code, acceptance)
        results = (primary, independent)
        passed = all(result.passed for result in results)
        total = failed = 0
        for result in results:
            for kind, count in re.findall(r"(\d+) (passed|failed|error)", result.stdout.splitlines()[-1] if result.stdout.splitlines() else ""):
                total += int(kind)
                if count != "passed":
                    failed += int(kind)
        output = "\n\n".join(
            f"{name} | exit {result.exit_code}\n{result.stdout}\n{result.stderr}".strip()
            for name, result in zip(("Coder tests", "Independent acceptance tests"), results)
        )
        if passed:
            feedback = []
        else:
            feedback = [
                f"{name} failed with exit {result.exit_code}. "
                + ("The runner timed out." if result.timed_out else "Correct the failing behavior in the trace.")
                for name, result in zip(("Coder suite", "Acceptance suite"), results) if not result.passed
            ]
        return QAReport(
            tests_passed=passed, total_tests=total, failed_tests=failed,
            execution_output=output[:10000], review_feedback=feedback,
            status="PASSED" if passed else "NEEDS_REVISION",
        )


async def local_runner(solution: str, tests: str) -> Execution:
    return await asyncio.to_thread(run_tests, solution, tests)
