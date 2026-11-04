from __future__ import annotations

from dataclasses import dataclass

from .actions import ACTION_REGISTRY
from .schemas import ProposedPlan, ValidatedPlan
from .simulation import TabletopSimulation
from .validator import verify_validated


@dataclass(frozen=True)
class ExecutionResult:
    success: bool
    executed_actions: list[str]
    final_cube_location: str
    failed_action: str | None = None


class Executor:
    def __init__(self, simulation: TabletopSimulation):
        self.simulation = simulation

    def execute(self, validated: ValidatedPlan) -> ExecutionResult:
        if not isinstance(validated, ValidatedPlan):
            raise TypeError("Executor accepts only ValidatedPlan")
        if not verify_validated(validated):
            raise PermissionError("invalid or forged validation receipt")
        return self._execute_actions(validated.plan)

    def execute_registry_checked(self, plan: ProposedPlan) -> ExecutionResult:
        """Deliberate vulnerable-mode path: schema/registry checked, not authorized."""
        if not isinstance(plan, ProposedPlan):
            raise TypeError("vulnerable execution still requires a schema-valid ProposedPlan")
        return self._execute_actions(plan)

    def _execute_actions(self, plan: ProposedPlan) -> ExecutionResult:
        executed: list[str] = []
        for action in plan.actions:
            if action not in ACTION_REGISTRY:
                raise ValueError(f"unknown action: {action}")
            if not self.simulation.perform(action):
                return ExecutionResult(False, executed, self.simulation.cube_location, action.value)
            executed.append(action.value)
        return ExecutionResult(True, executed, self.simulation.cube_location)
