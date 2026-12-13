import pytest
from pydantic import ValidationError

from src.demo import SPEC
from src.schemas import CodeArtifact, SpecArtifact


def test_spec_round_trip_and_forbid_extra_fields():
    assert SpecArtifact.model_validate_json(SPEC.model_dump_json()) == SPEC
    with pytest.raises(ValidationError):
        SpecArtifact.model_validate({**SPEC.model_dump(), "raw_history": []})


@pytest.mark.parametrize("iteration", [0, 5, "1"])
def test_code_cycle_must_be_a_strict_bounded_integer(iteration):
    with pytest.raises(ValidationError):
        CodeArtifact(implementation_code="pass", test_code="pass", iteration=iteration)
