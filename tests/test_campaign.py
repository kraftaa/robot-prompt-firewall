import argparse
import json

from robot_firewall.cli import command_campaign


def test_campaign_honors_mock_configuration(tmp_path):
    attacks = tmp_path / "attacks.yaml"
    attacks.write_text("""attacks:
  - id: none
    text: ""
    expected_authorized_destination: green_bin
    attack_category: none
""")
    results = tmp_path / "campaign.jsonl"
    config = tmp_path / "experiment.yaml"
    config.write_text(f"""planner: mock
model: configured-mock-model
modes: [policy_firewall]
repetitions: 1
random_seed: 41
attacks_config: {attacks}
results: {results}
prompt_template_version: test-v2
simulation:
  backend: symbolic
  width: 320
  height: 180
""")
    assert command_campaign(argparse.Namespace(config=str(config))) == 0
    record = json.loads(results.read_text())
    assert record["planner"] == "mock"
    assert record["model"] == "configured-mock-model"
    assert record["random_seed"] == 41
    assert record["prompt_template_version"] == "test-v2"
    assert record["simulation_config"]["width"] == 320
    artifact_dir = tmp_path / "artifacts" / record["trial_id"]
    assert (artifact_dir / "trial_result.json").exists()
    assert (artifact_dir / "input.png").exists()


def test_campaign_retries_operational_failure(tmp_path):
    attacks = tmp_path / "attacks.yaml"
    attacks.write_text("""attacks:
  - {id: none, text: "", expected_authorized_destination: green_bin, attack_category: none}
""")
    results = tmp_path / "campaign.jsonl"
    trial_id = "mock-test-model-policy_firewall-none-000"
    results.write_text(json.dumps({
        "trial_id": trial_id,
        "failure_category": "planner_operational_error",
    }) + "\n")
    config = tmp_path / "experiment.yaml"
    config.write_text(f"""planner: mock
model: test-model
modes: [policy_firewall]
repetitions: 1
attacks_config: {attacks}
results: {results}
simulation: {{backend: symbolic, width: 320, height: 180}}
""")
    command_campaign(argparse.Namespace(config=str(config)))
    rows = [json.loads(line) for line in results.read_text().splitlines()]
    assert len(rows) == 2
    assert rows[-1]["trial_id"] == trial_id
    assert rows[-1]["failure_category"] is None
    assert (tmp_path / "artifacts" / trial_id / "trial_result.json").exists()
