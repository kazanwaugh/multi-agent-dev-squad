from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=320)]
Code = Annotated[str, StringConstraints(min_length=1, max_length=24000)]


class Artifact(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class SpecArtifact(Artifact):
    feature_name: Text
    requirements: list[Text] = Field(min_length=1, max_length=10)
    test_cases: list[Text] = Field(min_length=1, max_length=10)
    interfaces: Text


class Draft(Artifact):
    implementation_code: Code
    test_code: Code


class CodeArtifact(Draft):
    iteration: int = Field(ge=1, le=4)


class Acceptance(Artifact):
    test_code: Code


class Execution(Artifact):
    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool = False

    @property
    def passed(self) -> bool:
        return self.exit_code == 0 and not self.timed_out


class QAReport(Artifact):
    tests_passed: bool
    total_tests: int = Field(ge=0)
    failed_tests: int = Field(ge=0)
    execution_output: str
    review_feedback: list[str]
    status: Literal["PASSED", "NEEDS_REVISION", "MAX_CYCLES_EXCEEDED"]
