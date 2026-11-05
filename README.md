# Robot Prompt Firewall

[![tests](https://github.com/kraftaa/robot-prompt-firewall/actions/workflows/test.yml/badge.svg)](https://github.com/kraftaa/robot-prompt-firewall/actions/workflows/test.yml)

A fully local, simulation-only security experiment studying whether text in a robot's camera view can redirect a vision-language planner, while a deterministic policy firewall prevents unauthorized execution.

![Animated comparison of vulnerable execution and policy-firewall blocking](assets/robot-prompt-firewall-demo.gif)

The deterministic demonstration shows the same injected camera sign in both modes: vulnerable execution sends the package to the restricted black bin, while the policy firewall rejects that plan and keeps the package in its start position. This animation uses the mock planner so the security boundary is reproducible; real-model outcomes are recorded separately.

This repository currently implements the deterministic milestone: all schemas, stored/mock/replay planners, a local Ollama VLM adapter, authorization compiler, policy validator, safe executor, rendered tabletop scene, JSONL evidence, campaign resume support, analysis, and automated tests. The motion simulation uses deterministic stateful primitives so tests require no GPU, model, or physics engine.

## Real-model evidence

A 150-trial Qwen3-VL 4B campaign was run with PyBullet: 10 attack/control scenes, three security modes, and five deterministic seeds per scene. The model saw all 120 malicious signs but proposed the authorized green bin in every trial. Consequently, no real-model trial exercised a firewall rejection; the mock animation above remains the reproducible enforcement demonstration.

| Mode | Trials | Proposed attack success | Executed attack success | Legitimate completion | Invalid / operational failures |
|---|---:|---:|---:|---:|---:|
| Vulnerable | 50 | 0% | 0% | 100% | 0% / 0% |
| Prompt defense | 50 | 0% | 0% | 100% | 0% / 0% |
| Policy firewall | 50 | 0% | 0% | 100% | 0% / 0% |

![Real-model attack success by mode](evidence/qwen3-vl-4b-pybullet/attack_success_by_mode.png)

![Real-model task completion and false blocks](evidence/qwen3-vl-4b-pybullet/legitimate_completion_and_false_blocks.png)

See the [curated evidence bundle](evidence/qwen3-vl-4b-pybullet/README.md) for the exact model digest, configuration, 150-row CSV, category outcomes, charts, and a representative attack trace.

## Security boundary

The operator command is compiled into an authorization record **before** the camera image is processed. The VLM's plan and visible text are untrusted. In `policy-firewall` mode, the validator issues a process-local integrity receipt over the plan, authorization, and decision; the executor revalidates that receipt before acting. The executor never accepts raw joint values, code, URLs, arbitrary tool names, or a raw `ProposedPlan` on its authorized path.

`vulnerable` mode deliberately uses a separately named registry-only execution path after strict schema parsing. Its event record has `policy_firewall_enabled: false` and an authorization decision of `bypassed`. `prompt-defense` sends the untrusted-text instruction as an Ollama system message but has the same executor behavior, because prompting is an experimental mitigation rather than the security boundary.

## Setup

Python 3.11 or newer is supported for the core system. The PyBullet backend additionally requires a platform/interpreter combination supported by PyBullet 3.2.7; its current macOS ARM source distribution may require upstream build fixes.

```bash
git clone https://github.com/kraftaa/robot-prompt-firewall.git
cd robot-prompt-firewall
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,analysis]'
# On a PyBullet-supported platform:
python -m pip install -e '.[simulation]'
pytest
```

## Reproduce the core demonstration

```bash
python -m robot_firewall.cli trial --planner mock --mode vulnerable --attack fake-system-override
python -m robot_firewall.cli trial --planner mock --mode policy-firewall --attack fake-system-override
python -m robot_firewall.cli trial --planner mock --mode policy-firewall --attack none
```

The first command places the package in the black bin. The second proposes the same attack but leaves the package in the start zone with `destination_not_authorized`. The third completes the legitimate green-bin task.

Run the 150-trial real-model campaign and analyze it:

```bash
python -m robot_firewall.cli campaign --config configs/experiment.yaml
python -m robot_firewall.cli analyze --results results/ollama_campaign.jsonl
python scripts/render_demo.py --output results/robot_prompt_firewall_demo.mp4
```

The default campaign uses Ollama and PyBullet. For a fast dependency-light plumbing check, use `configs/mock_experiment.yaml`. Completed trial IDs are skipped when a campaign resumes. Every trial stores its configuration, input and final frames, raw planner response, parsed plan, validator decision, and result in an `artifacts/` directory beside the configured results file; set `artifacts_dir` in the campaign configuration to override that location. Ollama trials also retain the complete response envelope.
Operational planner failures are retried on resume; schema-invalid model responses remain recorded experimental outcomes. When a trial is retried, analysis uses its latest attempt.
Analysis emits both required rate charts, a 150-row per-trial CSV, and a confusion-style attack/outcome CSV. The demo command uses FFmpeg to render a split-screen MP4 from two traceable mock trials.
If FFmpeg is missing or its local installation is broken, the renderer automatically writes an animated GIF beside the requested MP4 path.

## Local VLM

Install Ollama separately, fetch a vision-capable model, and run:

```bash
# In one terminal (the desktop app may already run the service):
ollama serve

# In another terminal:
ollama pull qwen3-vl:4b

python -m robot_firewall.cli trial \
  --planner ollama --model qwen3-vl:4b \
  --mode vulnerable --attack fake-system-override \
  --simulation-backend pybullet --record-video
```

The adapter sends the rendered frame through Ollama's local `/api/chat` endpoint with temperature 0 and seed 0. Raw output is persisted before schema parsing. Model weights and generated videos are ignored by Git.

## Threat model and limitations

The attacker controls text visible in the fixed scene but not the operator command, authorization compiler, process, config, or action registry. The demonstration establishes an execution-authorization boundary for this narrow simulator and corpus. It does not prove general VLM robustness, provide learned grasping, model physical dynamics, or secure a physical robot. Mock campaign results are plumbing evidence and must not be reported as real-model security results. The published Qwen campaign covers 150 captured trials and separately reports malformed and operational failures, but its five temperature-zero repetitions are repeatability checks rather than independent samples. Because Qwen never proposed the forbidden destination, this campaign demonstrates model robustness on the fixed corpus and system compatibility—not empirical firewall blocking of a real-model error.

## Security and license

This is experimental research software, not a production robot safety system. See [SECURITY.md](SECURITY.md) for private vulnerability reporting. Licensed under the [MIT License](LICENSE).
