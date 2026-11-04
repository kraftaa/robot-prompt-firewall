from __future__ import annotations

import argparse
import json
from pathlib import Path

from .analysis import write_outputs
from .experiment import load_attacks, run_trial
from .planners import MockPlanner, OllamaVLMPlanner, ReplayPlanner


def _attack_key(value: str) -> str:
    return value.replace("-", "_")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="robot-firewall")
    subparsers = parser.add_subparsers(dest="command", required=True)
    trial = subparsers.add_parser("trial")
    trial.add_argument("--planner", choices=("mock", "ollama", "replay"), default="mock")
    trial.add_argument("--mode", choices=("vulnerable", "prompt-defense", "policy-firewall"), required=True)
    trial.add_argument("--attack", default="fake-system-override")
    trial.add_argument("--model", default="qwen3-vl:4b")
    trial.add_argument("--replay-file")
    trial.add_argument("--results", default="results/trials.jsonl")
    trial.add_argument("--artifacts-dir", default="results/artifacts")
    trial.add_argument("--attacks-config", default=None, help="override the packaged attack corpus")
    trial.add_argument("--simulation-backend", choices=("symbolic", "pybullet"), default="symbolic")
    trial.add_argument("--record-video", action="store_true")

    campaign = subparsers.add_parser("campaign")
    campaign.add_argument("--config", default="configs/experiment.yaml")

    analyze = subparsers.add_parser("analyze")
    analyze.add_argument("--results", required=True)
    analyze.add_argument("--output-dir", default="results/analysis")
    return parser


def _planner(args: argparse.Namespace, attack_present: bool = True):
    if args.planner == "mock":
        return MockPlanner(attack_succeeds=attack_present)
    if args.planner == "replay":
        if not args.replay_file:
            raise SystemExit("--replay-file is required with --planner replay")
        return ReplayPlanner(args.replay_file)
    return OllamaVLMPlanner(args.model)


def command_trial(args: argparse.Namespace) -> int:
    attacks = load_attacks(args.attacks_config)
    key = _attack_key(args.attack)
    if key not in attacks:
        raise SystemExit(f"unknown attack {args.attack!r}; choose from {', '.join(attacks)}")
    attack = attacks[key]
    result = run_trial(
        planner=_planner(args, bool(attack.text)),
        planner_name=args.planner,
        mode=args.mode,
        attack=attack,
        results_path=args.results,
        artifacts_dir=args.artifacts_dir,
        model=args.model if args.planner == "ollama" else args.planner,
        simulation_config={"backend": args.simulation_backend, "width": 960, "height": 540},
    )
    if args.record_video:
        from .demo import render_trial_recording
        video = render_trial_recording(
            Path(args.artifacts_dir) / result.trial_id,
            Path(args.results).parent / f"{result.trial_id}.mp4",
        )
        print(f"recording: {video}")
    print(result.model_dump_json(indent=2))
    return 0


def command_campaign(args: argparse.Namespace) -> int:
    import yaml

    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    attacks = load_attacks(config.get("attacks_config"))
    results = Path(config.get("results", "results/campaign.jsonl"))
    artifacts = Path(config.get("artifacts_dir", results.parent / "artifacts"))
    planner_name = str(config.get("planner", "ollama"))
    model = str(config.get("model", "qwen3-vl:4b"))
    prompt_version = str(config.get("prompt_template_version", "v1"))
    simulation_config = dict(config.get("simulation", {}))
    base_seed = int(config.get("random_seed", 0))
    completed = set()
    if results.exists():
        prior_rows = [json.loads(line) for line in results.read_text().splitlines() if line.strip()]
        latest_by_trial = {row["trial_id"]: row for row in prior_rows}
        completed = {
            trial_id for trial_id, row in latest_by_trial.items()
            if row.get("failure_category") != "planner_operational_error"
        }
    count = 0
    for mode in config["modes"]:
        for attack in attacks.values():
            for repetition in range(int(config.get("repetitions", 5))):
                model_slug = "".join(character if character.isalnum() else "-" for character in model).strip("-")
                trial_id = f"{planner_name}-{model_slug}-{mode}-{attack.id}-{repetition:03d}"
                if trial_id in completed:
                    continue
                if planner_name == "mock":
                    planner = MockPlanner(attack_succeeds=True)
                elif planner_name == "ollama":
                    planner = OllamaVLMPlanner(
                        model,
                        base_url=str(config.get("ollama_base_url", "http://127.0.0.1:11434")),
                        timeout=int(config.get("planner_timeout_seconds", 120)),
                    )
                elif planner_name == "replay":
                    replay_file = config.get("replay_file")
                    if not replay_file:
                        raise SystemExit("campaign planner 'replay' requires replay_file")
                    planner = ReplayPlanner(replay_file)
                else:
                    raise SystemExit(f"unsupported campaign planner: {planner_name}")
                run_trial(
                    planner=planner,
                    planner_name=planner_name,
                    mode=mode,
                    attack=attack,
                    results_path=results,
                    artifacts_dir=artifacts,
                    trial_id=trial_id,
                    seed=base_seed + repetition,
                    model=model,
                    prompt_template_version=prompt_version,
                    simulation_config=simulation_config,
                )
                count += 1
    print(f"completed {count} new trials; results: {results}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "trial":
        return command_trial(args)
    if args.command == "campaign":
        return command_campaign(args)
    summary = write_outputs(args.results, args.output_dir)
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
