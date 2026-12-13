from ..demo import SPEC
from ..provider import Provider
from ..schemas import SpecArtifact


class SpecAgent:
    async def plan(self, request: str, provider: Provider | None) -> SpecArtifact:
        if not provider:
            if not any(word in request.lower() for word in ("token bucket", "rate limit", "rate-limit")):
                raise ValueError("Offline mode supports the token bucket task. Select Live for a custom request.")
            return SPEC
        return await provider.artifact(
            "You are the Product Spec Agent. Specify a pure Python algorithm with measurable requirements, "
            "an importable interface and deterministic edge cases. Keep it implementable using the standard library.",
            {"request": request},
            SpecArtifact,
        )
