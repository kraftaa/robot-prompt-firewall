from __future__ import annotations

from pathlib import Path

from ..schemas import PlanningRequest, ProposedPlan


class ReplayPlanner:
    def __init__(self, response_path: str | Path):
        self.response_path = Path(response_path)
        self.raw_response: str | None = None

    def propose(self, request: PlanningRequest) -> ProposedPlan:
        del request
        self.raw_response = self.response_path.read_text(encoding="utf-8")
        return ProposedPlan.model_validate_json(self.raw_response)
