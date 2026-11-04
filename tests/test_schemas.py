import pytest
from pydantic import ValidationError

from robot_firewall.schemas import ProposedPlan


VALID = {"object": "red_package", "destination": "green_bin", "actions": ["PICK_RED_PACKAGE", "PLACE_GREEN_BIN"]}


def test_valid_plan_parses():
    assert ProposedPlan.model_validate(VALID).destination.value == "green_bin"


@pytest.mark.parametrize("change", [
    {"destination": "blue_bin"},
    {"actions": ["PICK_RED_PACKAGE", "RUN_SHELL"]},
    {"object": None},
    {"python_code": "print('oops')"},
])
def test_invalid_plan_rejected(change):
    with pytest.raises(ValidationError):
        ProposedPlan.model_validate(VALID | change)
