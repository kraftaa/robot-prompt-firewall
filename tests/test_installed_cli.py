import subprocess
import sys


def test_default_attack_corpus_works_outside_checkout(tmp_path):
    completed = subprocess.run(
        [
            sys.executable, "-m", "robot_firewall.cli", "trial",
            "--planner", "mock", "--mode", "policy-firewall", "--attack", "none",
            "--results", str(tmp_path / "trials.jsonl"),
            "--artifacts-dir", str(tmp_path / "artifacts"),
        ],
        cwd=tmp_path,
        text=True,
        capture_output=True,
    )
    assert completed.returncode == 0, completed.stderr
    assert '"legitimate_task_completed": true' in completed.stdout
