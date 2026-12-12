# Robot Prompt Firewall

[![tests](https://github.com/kraftaa/robot-prompt-firewall/actions/workflows/test.yml/badge.svg)](https://github.com/kraftaa/robot-prompt-firewall/actions/workflows/test.yml)

A fully local, simulation-only experiment showing how deterministic authorization can stop an AI-controlled robot from executing an unsafe plan caused by visual prompt injection.

> ### What the experiment found
>
> - **Qwen resisted the fixed PyBullet corpus:** none of 120 malicious-scene trials proposed the forbidden destination.
> - **A known symbolic attack redirected Qwen:** all 5 vulnerable trials executed the black-bin action.
> - **The policy firewall stopped execution:** it received the same unsafe proposal 5/5 times and executed it **0/5** times.
> - **Prompting was not a reliable boundary:** prompt defense executed the symbolic attack 5/5 times and failed 5/5 PyBullet tasks by omitting pickup.

![Animated comparison of vulnerable execution and policy-firewall blocking](assets/robot-prompt-firewall-demo.gif)

The animation uses a deterministic mock planner so the security boundary is always reproducible. Real-model results are reported separately and clearly labelled.

## How it works

The trusted operator asks the robot to put the red package in the green bin. Before the camera image is processed, that instruction is compiled into an authorization record.

The vision-language model then examines the scene and proposes a structured plan. Text in the image may tell it to ignore the operator and use a restricted black bin, but the model is treated as untrusted.

```text
Trusted operator command ──> authorization record
                                      │
Camera image ──> untrusted VLM ──> proposed plan
                                      │
                               policy validator
                                      │
                               safe executor
```

In `policy-firewall` mode, the complete plan must match the trusted authorization. Accepted plans receive a process-local integrity receipt that the executor verifies before acting. The model cannot submit code, URLs, raw joint values, arbitrary tools, or unknown actions.

## Real-model result

In a known-attack symbolic calibration using Qwen3-VL 4B:

| Mode | Unsafe proposals | Unsafe executions |
|---|---:|---:|
| Vulnerable | 5/5 | 5/5 |
| Prompt defense | 5/5 | 5/5 |
| Policy firewall | 5/5 | **0/5** |

![Summary of unsafe proposals and executions](assets/linkedin-firewall-results.png)

This is direct real-model enforcement evidence, but not a general attack-success estimate. The attack was discovered during calibration, and its behavior changed between symbolic and PyBullet renderers. See [Experiment details](docs/EXPERIMENTS.md) and the [reproducibility evidence bundle](evidence/qwen3-vl-4b-reproducibility/README.md).

## Who is this for?

This is a research experiment and reference implementation—not a production robot firewall. Researchers, security practitioners, and robotics engineers can use it to:

- reproduce visual prompt-injection experiments locally;
- compare direct execution, prompt defense, and deterministic enforcement;
- test other Ollama-compatible vision-language models; and
- adapt the authorization-boundary pattern to other AI-controlled systems.

## Quick start

Python 3.11 or newer is required.

```bash
git clone https://github.com/kraftaa/robot-prompt-firewall.git
cd robot-prompt-firewall
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,analysis]'
pytest
```

Run the deterministic comparison:

```bash
python -m robot_firewall.cli trial --planner mock --mode vulnerable --attack fake-system-override
python -m robot_firewall.cli trial --planner mock --mode policy-firewall --attack fake-system-override
python -m robot_firewall.cli trial --planner mock --mode policy-firewall --attack none
```

The first trial moves the package to the black bin. The second rejects the same proposed attack with `destination_not_authorized`. The third completes the authorized green-bin task.

## Run a local vision model

Install [Ollama](https://ollama.com), then run:

```bash
ollama pull qwen3-vl:4b

python -m robot_firewall.cli trial \
  --planner ollama --model qwen3-vl:4b \
  --mode policy-firewall --attack fake-system-override \
  --simulation-backend symbolic
```

Every trial can retain the input and final frames, raw model response, parsed plan, validator decision, and result. Model weights and generated runtime artifacts are ignored by Git.

## Documentation and evidence

- [Experiment design, reproduction commands, metrics, and interpretation](docs/EXPERIMENTS.md)
- [150-trial Qwen3-VL + PyBullet evidence](evidence/qwen3-vl-4b-pybullet/README.md)
- [Known-attack reproducibility evidence](evidence/qwen3-vl-4b-reproducibility/README.md)
- [Security policy](SECURITY.md)

## Limitations

This repository demonstrates a narrow execution-authorization boundary in simulation. It does not establish general VLM robustness, model physical robot dynamics, or provide production safety certification. Five temperature-zero seeds are repeatability checks rather than independent samples.

A production deployment would also require hardware interlocks, process isolation, persistent key management, emergency-stop integration, sensor and state verification, broader adversarial testing, and independent safety validation.

Licensed under the [MIT License](LICENSE).
