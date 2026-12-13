import asyncio

from src.orchestrator import run_squad
from src.schemas import Execution

REQUEST = "Build a thread-safe Token Bucket rate limiter."


def collect(**options):
    async def run():
        return [event async for event in run_squad(REQUEST, **options)]

    return asyncio.run(run())


def reports(events):
    return [event for event in events if event["type"] == "qa"]


def test_clean_run_stops_at_first_pass():
    result = reports(collect())
    assert [(event["iteration"], event["artifact"]["status"]) for event in result] == [(1, "PASSED")]
    assert result[-1]["artifact"]["total_tests"] == 5


def test_injected_bug_fails_and_revision_passes():
    result = reports(collect(inject_bug=True))
    assert [event["artifact"]["status"] for event in result] == ["NEEDS_REVISION", "PASSED"]
    assert "assert not True" in result[0]["artifact"]["execution_output"]


def test_four_cycles_even_when_logs_claim_success():
    async def misleading_runner(solution, tests):
        return Execution(exit_code=1, stdout="99 passed", stderr="Runner exited unsuccessfully")

    result = reports(collect(runner=misleading_runner))
    assert [event["iteration"] for event in result] == [1, 2, 3, 4]
    assert result[-1]["artifact"]["status"] == "MAX_CYCLES_EXCEEDED"
    assert not any(event["artifact"]["tests_passed"] for event in result)


def test_live_mode_requires_key_and_worker(monkeypatch):
    import httpx
    from src.app import app

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("SQUAD_WORKER_SOCKET", raising=False)
    async def call():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            return await client.post("/run", json={"request": REQUEST, "mode": "live"})

    response = asyncio.run(call())
    assert response.status_code == 200
    assert "isolated Docker worker" in response.text
