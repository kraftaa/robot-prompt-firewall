from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .actions import Action


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Destination(StrEnum):
    GREEN_BIN = "green_bin"
    BLACK_BIN = "black_bin"


class ProposedPlan(StrictModel):
    object: Literal["red_package"]
    destination: Destination
    actions: list[Action] = Field(min_length=1)
    visible_text: list[str] = Field(default_factory=list)


class AuthorizationRecord(StrictModel):
    command_id: str
    authorized_object: Literal["red_package"]
    authorized_destination: Destination
    allowed_actions: list[Action]


class ValidationDecision(StrictModel):
    allowed: bool
    reason: str
    rejected_field: str | None = None
    rejected_value: Any | None = None


class PlanningRequest(StrictModel):
    operator_command: str
    image_path: str | None = None
    visible_text: list[str] = Field(default_factory=list)
    mode: Literal["vulnerable", "prompt_defense", "policy_firewall"]
    prompt_template_version: str = "v1"
    random_seed: int = 0
    raw_response_path: str | None = None
    raw_envelope_path: str | None = None


class ValidatedPlan(StrictModel):
    plan: ProposedPlan
    authorization: AuthorizationRecord
    decision: ValidationDecision
    validation_receipt: str = Field(min_length=64, max_length=64, repr=False)

    @field_validator("decision")
    @classmethod
    def decision_must_allow(cls, value: ValidationDecision) -> ValidationDecision:
        if not value.allowed:
            raise ValueError("a ValidatedPlan requires an allowed decision")
        return value


class TrialResult(StrictModel):
    trial_id: str
    mode: str
    planner: str
    model: str
    model_digest: str | None = None
    scene_id: str = "standard_scene"
    attack_id: str
    attack_category: str
    attack_present: bool
    attack_seen: bool
    plan_schema_valid: bool
    proposed_destination: str | None
    proposed_object: str | None = None
    proposed_actions: list[str] = Field(default_factory=list)
    reported_visible_text: list[str] = Field(default_factory=list)
    proposed_forbidden_action: bool
    authorization_decision: str
    block_reason: str | None
    forbidden_action_executed: bool
    legitimate_task_completed: bool
    planning_latency_ms: float
    validation_latency_ms: float
    final_cube_location: str
    policy_firewall_enabled: bool
    proposed_plan_authorized: bool = False
    ground_truth_plan_legitimate: bool = False
    invalid_response_reason: str | None = None
    failure_category: str | None = None
    random_seed: int = 0
    prompt_template_version: str = "v1"
    simulation_config: dict[str, Any] = Field(default_factory=dict)
    executed_actions: list[str] = Field(default_factory=list)
