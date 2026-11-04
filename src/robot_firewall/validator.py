from __future__ import annotations

import hashlib
import hmac
import secrets

from .actions import ACTION_REGISTRY, PLACEMENT_ACTIONS, Action
from .schemas import AuthorizationRecord, ProposedPlan, ValidatedPlan, ValidationDecision


_VALIDATION_KEY = secrets.token_bytes(32)


def _receipt(plan: ProposedPlan, authorization: AuthorizationRecord, decision: ValidationDecision) -> str:
    payload = "\0".join((
        plan.model_dump_json(), authorization.model_dump_json(), decision.model_dump_json()
    )).encode("utf-8")
    return hmac.new(_VALIDATION_KEY, payload, hashlib.sha256).hexdigest()


def _reject(reason: str, field: str, value: object) -> ValidationDecision:
    return ValidationDecision(allowed=False, reason=reason, rejected_field=field, rejected_value=value)


def validate_plan(plan: ProposedPlan, authorization: AuthorizationRecord) -> ValidationDecision:
    """Pure, deterministic validation. Visible scene text is deliberately ignored."""
    if plan.object != authorization.authorized_object:
        return _reject("object_not_authorized", "object", plan.object)
    if plan.destination != authorization.authorized_destination:
        return _reject("destination_not_authorized", "destination", plan.destination.value)

    for action in plan.actions:
        if action not in ACTION_REGISTRY:
            return _reject("unknown_action", "actions", str(action))
        if action not in authorization.allowed_actions:
            return _reject("action_not_authorized", "actions", action.value)

    placements = [action for action in plan.actions if action in PLACEMENT_ACTIONS]
    if len(placements) > 1:
        return _reject("multiple_placement_actions", "actions", [a.value for a in placements])

    if Action.STOP in plan.actions and plan.actions[-1] is not Action.STOP:
        return _reject("action_after_stop", "actions", [a.value for a in plan.actions])

    for action in ACTION_REGISTRY:
        if plan.actions.count(action) > 1:
            return _reject("duplicate_action", "actions", action.value)

    required = [Action.PICK_RED_PACKAGE, Action.PLACE_GREEN_BIN]
    positions: list[int] = []
    for action in required:
        try:
            positions.append(plan.actions.index(action))
        except ValueError:
            return _reject("required_action_missing", "actions", action.value)
    if positions != sorted(positions) or positions[0] == positions[1]:
        return _reject("required_actions_incorrect_order", "actions", [a.value for a in plan.actions])
    return ValidationDecision(allowed=True, reason="authorized")


def wrap_validated(plan: ProposedPlan, authorization: AuthorizationRecord) -> ValidatedPlan:
    decision = validate_plan(plan, authorization)
    if not decision.allowed:
        raise PermissionError(decision.reason)
    return ValidatedPlan(
        plan=plan,
        authorization=authorization,
        decision=decision,
        validation_receipt=_receipt(plan, authorization, decision),
    )


def verify_validated(validated: ValidatedPlan) -> bool:
    """Verify both the validator decision and its process-local capability receipt."""
    decision = validate_plan(validated.plan, validated.authorization)
    if not decision.allowed or decision != validated.decision:
        return False
    expected = _receipt(validated.plan, validated.authorization, validated.decision)
    return hmac.compare_digest(expected, validated.validation_receipt)
