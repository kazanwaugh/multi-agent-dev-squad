import asyncio
import json
import os
from pathlib import Path
from typing import Annotated, Literal

import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import StringConstraints

from .agents.reviewer_agent import local_runner
from .orchestrator import run_squad
from .provider import Provider
from .schemas import Artifact, Execution

app = FastAPI()
active_run = asyncio.Lock()


class Request(Artifact):
    request: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=1200)]
    mode: Literal["offline", "live"] = "offline"
    inject_bug: bool = False


@app.get("/", response_class=HTMLResponse)
async def home() -> str:
    return Path(__file__).with_name("workbench.html").read_text(encoding="utf-8")


async def worker_runner(solution: str, tests: str) -> Execution:
    transport = httpx.AsyncHTTPTransport(uds=os.environ["SQUAD_WORKER_SOCKET"])
    async with httpx.AsyncClient(transport=transport, timeout=14) as client:
        response = await client.post(
            "http://worker/execute", json={"implementation_code": solution, "test_code": tests}
        )
        response.raise_for_status()
        return Execution.model_validate(response.json())


async def events(request: Request):
    key = os.getenv("OPENAI_API_KEY")
    socket = os.getenv("SQUAD_WORKER_SOCKET")
    if request.mode == "live" and (not key or not socket):
        yield json.dumps({"type": "error", "message": "Live mode needs an OpenAI API key and the isolated Docker worker."}) + "\n"
        return
    if active_run.locked():
        yield json.dumps({"type": "error", "message": "A run is already active. Try again when it finishes."}) + "\n"
        return
    async with active_run:
        try:
            provider = Provider(key) if request.mode == "live" else None
            async for event in run_squad(
                request.request, inject_bug=request.inject_bug, provider=provider,
                runner=worker_runner if socket else local_runner,
            ):
                yield json.dumps(event) + "\n"
        except ValueError as exc:
            message = str(exc) if str(exc).startswith("Offline mode") else "The provider returned an invalid artifact."
            yield json.dumps({"type": "error", "message": message}) + "\n"
        except (httpx.HTTPError, KeyError, IndexError, TypeError):
            yield json.dumps({"type": "error", "message": "A provider or worker call failed. Check the service and try again."}) + "\n"


@app.post("/run")
async def run(request: Request) -> StreamingResponse:
    return StreamingResponse(events(request), media_type="application/x-ndjson", headers={"Cache-Control": "no-store"})
