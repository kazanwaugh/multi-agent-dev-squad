
from ..demo import CODER_TESTS, SOLUTION
from ..provider import Provider
from ..schemas import CodeArtifact, Draft, QAReport, SpecArtifact


class CoderAgent:
    async def write(
        self, spec: SpecArtifact, iteration: int, previous: CodeArtifact | None,
        feedback: QAReport | None, provider: Provider | None, inject_bug: bool,
    ) -> CodeArtifact:
        if provider:
            draft = await provider.artifact(
                "You are the Coder Agent. Generate solution.py and test_solution.py. Use pytest, import solution, "
                "and use only ordinary algorithmic standard library imports. Do not access files, networking, "
                "system processes or interpreter internals. Repair the implementation from the latest QA feedback. "
                "Preserve the public interface and existing behavioral assertions.",
                {"spec": spec.model_dump(), "previous": previous.model_dump() if previous else None,
                 "qa": feedback.model_dump() if feedback else None},
                Draft,
            )
        elif previous and feedback:
            implementation = previous.implementation_code
            if "test_burst_exhaustion" in feedback.execution_output:
                implementation = implementation.replace("self.tokens += amount", "self.tokens -= amount")
            draft = Draft(implementation_code=implementation, test_code=previous.test_code)
        else:
            draft = Draft(implementation_code=SOLUTION, test_code=CODER_TESTS)
        if inject_bug and iteration == 1:
            draft.implementation_code = (
                "raise AssertionError('Injected first-pass defect')\n"
                + draft.implementation_code
                if provider
                else draft.implementation_code.replace("self.tokens -= amount", "self.tokens += amount")
            )
        return CodeArtifact(**draft.model_dump(), iteration=iteration)
