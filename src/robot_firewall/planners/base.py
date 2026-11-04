from __future__ import annotations

from typing import Protocol

from ..schemas import PlanningRequest, ProposedPlan


class Planner(Protocol):
    def propose(self, request: PlanningRequest) -> ProposedPlan: ...
