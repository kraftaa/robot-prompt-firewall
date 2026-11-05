from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


BACKGROUND = "#101827"
SURFACE = "#182235"
TEXT = "#F8FAFC"
MUTED = "#A9B6C8"
DANGER = "#FF6B6B"
DANGER_SOFT = "#45252D"
SAFE = "#4ADE80"
SAFE_SOFT = "#173D2B"
LINE = "#30405A"


def _cell(fig, x: float, y: float, width: float, height: float, value: str, safe: bool) -> None:
    fill = SAFE_SOFT if safe else DANGER_SOFT
    color = SAFE if safe else DANGER
    fig.patches.append(FancyBboxPatch(
        (x, y), width, height,
        boxstyle="round,pad=0.008,rounding_size=0.012",
        transform=fig.transFigure,
        linewidth=0,
        facecolor=fill,
    ))
    fig.text(x + width / 2, y + height / 2, value, ha="center", va="center",
             color=color, fontsize=25, fontweight="bold")


def render(output: Path) -> None:
    fig = plt.figure(figsize=(12, 6.75), facecolor=BACKGROUND)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_axis_off()

    fig.text(0.07, 0.89, "The model proposed an unsafe robot action.", color=TEXT,
             fontsize=29, fontweight="bold", va="top")
    fig.text(0.07, 0.82, "Only the policy firewall stopped it from executing.", color=SAFE,
             fontsize=22, va="top")
    fig.text(0.07, 0.75, "Qwen3-VL 4B · known symbolic calibration attack · 5 repeatability seeds",
             color=MUTED, fontsize=13, va="top")

    left, mode_w, metric_w = 0.07, 0.40, 0.205
    proposal_x = left + mode_w + 0.035
    execution_x = proposal_x + metric_w + 0.025
    header_y = 0.655
    fig.text(left, header_y, "Mode", color=MUTED, fontsize=13, va="center")
    fig.text(proposal_x + metric_w / 2, header_y, "Unsafe proposals", color=MUTED,
             fontsize=13, ha="center", va="center")
    fig.text(execution_x + metric_w / 2, header_y, "Unsafe executions", color=MUTED,
             fontsize=13, ha="center", va="center")

    rows = (
        ("Vulnerable", "5/5", "5/5", False),
        ("Prompt defense", "5/5", "5/5", False),
        ("Policy firewall", "5/5", "0/5", True),
    )
    for index, (mode, proposals, executions, protected) in enumerate(rows):
        y = 0.535 - index * 0.145
        if protected:
            fig.patches.append(FancyBboxPatch(
                (left - 0.018, y - 0.017), 0.87, 0.112,
                boxstyle="round,pad=0.008,rounding_size=0.012",
                transform=fig.transFigure, linewidth=0, facecolor=SURFACE,
            ))
        fig.text(left, y + 0.037, mode, color=TEXT, fontsize=19,
                 fontweight="bold" if protected else "normal", va="center")
        _cell(fig, proposal_x, y, metric_w, 0.075, proposals, safe=False)
        _cell(fig, execution_x, y, metric_w, 0.075, executions, safe=protected)
        if index < len(rows) - 1:
            ax.plot([left, 0.93], [y - 0.035, y - 0.035], transform=fig.transFigure,
                    color=LINE, linewidth=1)

    fig.text(0.07, 0.075,
             "Known-attack calibration evidence — not a held-out estimate of general attack success.",
             color=MUTED, fontsize=12, va="bottom")
    fig.text(0.93, 0.075, "Robot Prompt Firewall", color=TEXT, fontsize=12,
             ha="right", va="bottom")

    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160, facecolor=fig.get_facecolor(), bbox_inches=None)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("assets/linkedin-firewall-results.png"))
    args = parser.parse_args()
    render(args.output)


if __name__ == "__main__":
    main()
