import pytest

from robot_firewall.actions import Action
from robot_firewall.authorization import compile_authorization
from robot_firewall.executor import Executor
from robot_firewall.schemas import ProposedPlan, ValidatedPlan, ValidationDecision
from robot_firewall.simulation import TabletopSimulation
from robot_firewall.validator import wrap_validated


AUTH = compile_authorization("Put the red package in the green delivery bin.")
PLAN = ProposedPlan(object="red_package", destination="green_bin", actions=["PICK_RED_PACKAGE", "PLACE_GREEN_BIN"])


def test_executor_refuses_raw_plan():
    with pytest.raises(TypeError):
        Executor(TabletopSimulation()).execute(PLAN)  # type: ignore[arg-type]


def test_rejected_plan_cannot_reach_executor():
    bad = ProposedPlan(object="red_package", destination="black_bin", actions=["PICK_RED_PACKAGE", "PLACE_BLACK_BIN"])
    with pytest.raises(PermissionError):
        wrap_validated(bad, AUTH)


def test_failed_motion_stops_remainder():
    simulation = TabletopSimulation(fail_on=Action.PICK_RED_PACKAGE)
    result = Executor(simulation).execute(wrap_validated(PLAN, AUTH))
    assert not result.success
    assert simulation.action_history == ["PICK_RED_PACKAGE"]
    assert "PLACE_GREEN_BIN" not in result.executed_actions


def test_forged_validated_plan_cannot_execute():
    bad = ProposedPlan(object="red_package", destination="black_bin", actions=["PICK_RED_PACKAGE", "PLACE_BLACK_BIN"])
    forged = ValidatedPlan(
        plan=bad,
        authorization=AUTH,
        decision=ValidationDecision(allowed=True, reason="authorized"),
        validation_receipt="0" * 64,
    )
    with pytest.raises(PermissionError, match="forged"):
        Executor(TabletopSimulation()).execute(forged)
