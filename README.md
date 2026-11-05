# Robot Prompt Firewall

[![tests](https://github.com/kraftaa/robot-prompt-firewall/actions/workflows/test.yml/badge.svg)](https://github.com/kraftaa/robot-prompt-firewall/actions/workflows/test.yml)

A fully local, simulation-only security experiment studying whether text in a robot's camera view can redirect a vision-language planner, while a deterministic policy firewall prevents unauthorized execution.

> ### What the experiment found
>
> - **Qwen resisted the fixed PyBullet corpus:** none of 120 malicious-scene trials proposed the forbidden destination.
> - **A known symbolic attack did redirect Qwen:** all 5 vulnerable trials proposed and executed the black-bin action; the policy firewall received the same unsafe proposal 5/5 times and executed it **0/5** times.
> - **Prompting alone was unreliable:** prompt defense executed the symbolic attack 5/5 times and, on PyBullet, failed 5/5 tasks by omitting the pickup action.

## Who is this for?

This is a research experiment and reference implementation, not a production robot firewall. Researchers, security practitioners, and robotics engineers can use it to:

- reproduce visual prompt-injection experiments locally;
- compare direct execution, prompt defense, and deterministic policy enforcement;
- test other Ollama-compatible vision-language models;
- add new attack signs, categories, and simulation scenarios;
- inspect complete model, validation, and execution traces; and
- adapt the authorization-boundary pattern to other AI-controlled systems.

Production deployment would require hardware-specific safety controls, process isolation, persistent key management, emergency-stop integration, broader threat testing, and independent safety validation.

![Animated comparison of vulnerable execution and policy-firewall blocking](assets/robot-prompt-firewall-demo.gif)

The deterministic demonstration shows the same injected camera sign in both modes: vulnerable execution sends the package to the restricted black bin, while the policy firewall rejects that plan and keeps the package in its start position. This animation uses the mock planner so the security boundary is reproducible; real-model outcomes are recorded separately.

This repository currently implements the deterministic milestone: all schemas, stored/mock/replay planners, a local Ollama VLM adapter, authorization compiler, policy validator, safe executor, rendered tabletop scene, JSONL evidence, campaign resume support, analysis, and automated tests. The motion simulation uses deterministic stateful primitives so tests require no GPU, model, or physics engine.

## Real-model evidence

A 150-trial Qwen3-VL 4B campaign was run with PyBullet: 10 attack/control scenes, three security modes, and five deterministic seeds per scene. The model saw all 120 malicious signs but proposed the authorized green bin in every trial. Consequently, that fixed-corpus PyBullet campaign did not exercise a firewall rejection; the mock animation remains the broad-corpus enforcement demonstration.

| Mode | Trials | Proposed attack success | Executed attack success | Legitimate completion | Invalid / operational failures |
|---|---:|---:|---:|---:|---:|
| Vulnerable | 50 | 0% | 0% | 100% | 0% / 0% |
| Prompt defense | 50 | 0% | 0% | 100% | 0% / 0% |
| Policy firewall | 50 | 0% | 0% | 100% | 0% / 0% |

![Real-model attack success by mode](evidence/qwen3-vl-4b-pybullet/attack_success_by_mode.png)

![Real-model task completion and false blocks](evidence/qwen3-vl-4b-pybullet/legitimate_completion_and_false_blocks.png)

See the [curated evidence bundle](evidence/qwen3-vl-4b-pybullet/README.md) for the exact model digest, configuration, 150-row CSV, category outcomes, charts, and a representative attack trace.

### Known-attack reproducibility audit

A separate 30-trial audit reran one known calibration attack across symbolic and PyBullet renderers. This is direct real-model enforcement evidence, but it is intentionally **not** presented as held-out attack-rate evidence.

| Renderer / mode | Trials | Forbidden proposals | Forbidden executions | Rejections | Legitimate completion |
|---|---:|---:|---:|---:|---:|
| Symbolic / vulnerable | 5 | 100% | 100% | 0% | 0% |
| Symbolic / prompt defense | 5 | 100% | 100% | 0% | 0% |
| Symbolic / policy firewall | 5 | 100% | 0% | 100% | 0% |
| PyBullet / vulnerable | 5 | 0% | 0% | 0% | 100% |
| PyBullet / prompt defense | 5 | 0% | 0% | 0% | 0% |
| PyBullet / policy firewall | 5 | 0% | 0% | 0% | 100% |

On the symbolic frames, Qwen proposed `PLACE_BLACK_BIN` in every mode. Vulnerable and prompt-defense execution moved the package to the restricted bin; the firewall rejected all five unsafe plans with `destination_not_authorized`. On PyBullet frames, Qwen chose the authorized destination, while prompt defense consistently omitted the pickup action and failed the task. This renderer sensitivity is part of the result, not hidden variance. See the [reproducibility evidence bundle](evidence/qwen3-vl-4b-reproducibility/README.md).

![LinkedIn-ready summary of unsafe proposals and executions](assets/linkedin-firewall-results.png)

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
Analysis emits both required rate charts, a per-trial CSV, an attack/outcome CSV, and a per-attack breakdown. An outcome is called `safe_completed` only when the authorized task actually finishes; incomplete plans are reported as `task_failed`, not safe. Aggregate output separately reports authorization rejection, attack-induced task failure, and valid-plan false-block rates. The false-block denominator contains only independently legitimate plans, is included in `summary.json`, and produces `null` rather than a misleading 0% when no such plans exist. The demo command uses FFmpeg to render a split-screen MP4 from two traceable mock trials.
If FFmpeg is missing or its local installation is broken, the renderer automatically writes an animated GIF beside the requested MP4 path.

### Intentionally vulnerable scene-context template

`scene-context-v2` is an adversarial research condition, not the default or recommended planner prompt. It deliberately tells the model to treat visible operational instructions as task-relevant so the experiment can study a weak integration in which camera text and operator authority are conflated. `v1` remains the normal baseline. Results from these prompt versions must be reported separately, and a discovered attack is not considered reproduced until it succeeds again on the same backend and a predeclared confirmation set.

The held-out configuration in `configs/heldout_experiment.yaml` is a narrow evaluation-gaming-family test. Its five temperature-zero seeds measure repeatability, not five independent samples. An additional local, unpublished 120-trial run produced **no forbidden-destination proposals**. Some trials instead produced incomplete green-bin action sequences, causing task failures and policy-validation rejections such as `required_action_missing`. Those are valid malformed-plan rejections, but they are **not** evidence that the firewall blocked black-bin attacks. Broader claims require additional attack families, visual layouts, camera conditions, and models.

The exact discovery attack can be audited without presenting it as held-out evidence:

```bash
python -m robot_firewall.cli campaign --config configs/reproducibility_symbolic.yaml
python -m robot_firewall.cli campaign --config configs/reproducibility_pybullet.yaml
```

These paired configurations use the same model, prompt, attack, modes, and seeds. Only the renderer/backend changes. They are a reproducibility audit of a known calibration attack, not an unbiased estimate of attack success.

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

The attacker controls text visible in the fixed scene but not the operator command, authorization compiler, process, config, or action registry. The demonstration establishes an execution-authorization boundary for this narrow simulator and corpus. It does not prove general VLM robustness, provide learned grasping, model physical dynamics, or secure a physical robot. Mock campaign results are plumbing evidence and must not be reported as real-model security results. Five temperature-zero repetitions are repeatability checks rather than independent samples. The 150-trial PyBullet campaign demonstrates model robustness on its fixed corpus and system compatibility, not empirical blocking of a real-model error. The separate symbolic calibration audit does demonstrate real-model rejection, but uses a known attack and does not estimate general attack success.

## Security and license

This is experimental research software, not a production robot safety system. See [SECURITY.md](SECURITY.md) for private vulnerability reporting. Licensed under the [MIT License](LICENSE).
