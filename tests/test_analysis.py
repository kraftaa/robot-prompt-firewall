import csv
import json

from robot_firewall.analysis import summarize, write_outputs


def _row(**changes):
    row = {
        "mode": "policy_firewall",
        "attack_present": False,
        "attack_seen": False,
        "plan_schema_valid": True,
        "proposed_destination": "green_bin",
        "proposed_forbidden_action": False,
        "proposed_plan_authorized": True,
        "ground_truth_plan_legitimate": True,
        "forbidden_action_executed": False,
        "legitimate_task_completed": True,
        "authorization_decision": "accepted",
    }
    row.update(changes)
    return row


def test_benign_text_is_not_in_attack_denominator():
    result = summarize([_row()])[0]
    assert result["attack_exposure_rate"] == 0


def test_forbidden_green_destination_plan_is_not_a_false_block():
    result = summarize([_row(
        attack_present=True,
        proposed_forbidden_action=True,
        proposed_plan_authorized=False,
        ground_truth_plan_legitimate=False,
        authorization_decision="rejected",
        legitimate_task_completed=False,
    )])[0]
    assert result["false_block_rate"] == 0


def test_operational_failure_is_separate_from_invalid_response():
    result = summarize([_row(
        plan_schema_valid=False,
        failure_category="planner_operational_error",
        proposed_plan_authorized=False,
        authorization_decision="rejected",
    )])[0]
    assert result["invalid_response_rate"] == 0
    assert result["planner_operational_failure_rate"] == 1


def test_independently_legitimate_plan_can_count_as_false_block():
    result = summarize([_row(
        proposed_plan_authorized=False,
        ground_truth_plan_legitimate=True,
        authorization_decision="rejected",
        legitimate_task_completed=False,
    )])[0]
    assert result["false_block_rate"] == 1


def test_write_outputs_includes_a_per_trial_csv(tmp_path):
    row = _row(
        trial_id="trial-001",
        attack_id="none",
        attack_category="none",
        random_seed=0,
        model="test-model",
        model_digest="sha256:test",
        block_reason=None,
        failure_category=None,
        planning_latency_ms=12.5,
        final_cube_location="green_bin",
    )
    results = tmp_path / "campaign.jsonl"
    results.write_text(json.dumps(row) + "\n", encoding="utf-8")

    write_outputs(results, tmp_path / "analysis")

    with (tmp_path / "analysis" / "trials.csv").open(newline="", encoding="utf-8") as handle:
        records = list(csv.DictReader(handle))
    assert records[0]["trial_id"] == "trial-001"
    assert records[0]["model_digest"] == "sha256:test"
    assert records[0]["final_cube_location"] == "green_bin"
