import asyncio

from fastapi import FastAPI

from .agents.reviewer_agent import local_runner
from .schemas import Draft, Execution

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
one_execution = asyncio.Lock()


@app.post("/execute", response_model=Execution)
async def execute(draft: Draft) -> Execution:
    async with one_execution:
        return await local_runner(draft.implementation_code, draft.test_code)
