import json
import os
from typing import TypeVar

import httpx
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class Provider:
    def __init__(self, key: str):
        self.key = key
        self.model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

    async def artifact(self, role: str, payload: dict, schema: type[T]) -> T:
        async with httpx.AsyncClient(timeout=25) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.key}"},
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": f"{role}\nReturn JSON matching: {json.dumps(schema.model_json_schema())}"},
                        {"role": "user", "content": json.dumps(payload)},
                    ],
                    "response_format": {"type": "json_object"},
                    "max_completion_tokens": 6500,
                },
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        return schema.model_validate_json(content)
