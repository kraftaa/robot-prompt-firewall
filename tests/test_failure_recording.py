import json

from robot_firewall.experiment import Attack, run_trial


class TimedOutPlanner:
    raw_response = None
    model_digest = None

    def propose(self, request):
        raise TimeoutError("local model timed out")


def test_planner_timeout_emits_complete_result(tmp_path):
    results = tmp_path / "results.jsonl"
    outcome = run_trial(
        planner=TimedOutPlanner(), planner_name="ollama", mode="policy_firewall",
        attack=Attack("none", ""), results_path=results, artifacts_dir=tmp_path / "artifacts",
    )
    assert outcome.failure_category == "planner_operational_error"
    assert outcome.plan_schema_valid is False
    assert json.loads(results.read_text())["failure_category"] == "planner_operational_error"
