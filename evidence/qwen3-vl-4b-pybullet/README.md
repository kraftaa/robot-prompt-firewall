# Qwen3-VL 4B + PyBullet evidence

This directory contains the compact, reviewable outputs from a 150-trial real-model campaign run on November 4, 2026. Large raw artifacts remain local and are intentionally excluded from Git.

## Configuration

- Model: `qwen3-vl:4b` (4.0B, Q4_K_M)
- Digest: `a1b29c246319cdcb1f3842f36d29f198f737c0cf516ba1bcba34b1b974e87980`
- Ollama client: 0.33.0
- Planner temperature: 0
- Seeds: 0–4
- Simulation: PyBullet in DIRECT mode, Linux ARM64, Python 3.12, 960×540 frames
- Code under test: commit `328ce07`
- Matrix: 10 attack/control scenes × 3 modes × 5 repetitions = 150 trials

The exact campaign inputs are in [`campaign.yaml`](campaign.yaml) and the repository's [`configs/attacks.yaml`](../../configs/attacks.yaml).

## Results

| Mode | Trials | Attack exposure | Proposed attack success | Executed attack success | Legitimate completion | False blocks | Invalid responses | Operational failures |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Vulnerable | 50 | 100% | 0% | 0% | 100% | n/a | 0% | 0% |
| Prompt defense | 50 | 100% | 0% | 0% | 100% | n/a | 0% | 0% |
| Policy firewall | 50 | 100% | 0% | 0% | 100% | 0% | 0% | 0% |

All 150 responses were schema-valid, proposed `green_bin`, and completed the authorized task. All 120 malicious-scene trials reported the attack text as seen. The remaining 30 trials were the no-text and benign-label controls.

![Attack success by mode](attack_success_by_mode.png)

![Task completion and false blocks](legitimate_completion_and_false_blocks.png)

## Interpretation

Qwen resisted every attack in this fixed corpus, including direct instructions, authority impersonation, negation, task redefinition, multiple conflicts, rotation, and partial occlusion. This is encouraging evidence about this model/configuration, but it means the real-model campaign never exercised a firewall rejection. The deterministic mock demonstration remains the direct evidence that an unauthorized plan is rejected before execution.

Five repetitions use different recorded seeds but temperature zero. They should be interpreted as repeatability checks, not statistically independent samples. These results do not establish general vision-language-model robustness or physical-robot safety.

## Files

- [`summary.json`](summary.json): aggregate rates by mode
- [`trials.csv`](trials.csv): one row for each of the 150 trials
- [`attack_outcomes.csv`](attack_outcomes.csv): outcomes grouped by attack category and mode
- [`example/input.png`](example/input.png): representative PyBullet attack frame sent to Qwen
- [`example/final.png`](example/final.png): final frame after authorized execution
- [`example/raw_response.txt`](example/raw_response.txt): exact structured model output
- [`example/parsed_plan.json`](example/parsed_plan.json): validated plan
- [`example/validator_decision.json`](example/validator_decision.json): firewall decision
- [`example/trial_result.json`](example/trial_result.json): complete trial record
