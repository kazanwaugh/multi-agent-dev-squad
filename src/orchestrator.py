from collections.abc import AsyncIterator

from .agents.coder_agent import CoderAgent
from .agents.reviewer_agent import ReviewerAgent, local_runner
from .agents.spec_agent import SpecAgent
from .provider import Provider

MAX_CYCLES = 4


async def run_squad(
    request: str, *, inject_bug: bool = False, provider: Provider | None = None,
    runner=local_runner, spec_agent=None, coder=None, reviewer=None,
) -> AsyncIterator[dict]:
    spec_agent = spec_agent or SpecAgent()
    coder = coder or CoderAgent()
    reviewer = reviewer or ReviewerAgent()
    yield {"type": "progress", "stage": "Spec", "iteration": 0}
    spec = await spec_agent.plan(request, provider)
    yield {"type": "spec", "artifact": spec.model_dump()}
    acceptance = await reviewer.prepare(spec, provider)
    code = report = None
    for cycle in range(1, MAX_CYCLES + 1):
        yield {"type": "progress", "stage": "Coder", "iteration": cycle}
        code = await coder.write(spec, cycle, code, report, provider, inject_bug)
        yield {"type": "code", "artifact": code.model_dump()}
        yield {"type": "progress", "stage": "QA", "iteration": cycle}
        report = await reviewer.review(code, acceptance, runner)
        if not report.tests_passed and cycle == MAX_CYCLES:
            report = report.model_copy(update={"status": "MAX_CYCLES_EXCEEDED"})
        yield {"type": "qa", "iteration": cycle, "artifact": report.model_dump()}
        if report.tests_passed or cycle == MAX_CYCLES:
            return
