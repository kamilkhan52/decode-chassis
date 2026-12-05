"""Plot EXP16's H100 predictions and the fixed-design chassis bandwidth stress test."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt

from style import BLUE, GRID, INK, INK2, ORANGE, RED, RES, VIOLET, apply

RESULTS = RES / "EXP16"


def timing_chart(ax, mobile):
    data = json.loads((RESULTS / "analysis.json").read_text())
    cohorts = data["cohorts"]
    series = [
        ("original", "qwen3_8b", "Qwen3-8B, original", ORANGE, "o"),
        ("graph_no_min_tokens", "qwen3_8b", "Qwen3-8B, sampler control", INK2, "x"),
        ("graph_no_min_tokens", "qwen3_30b_a3b", "Qwen3-30B-A3B, retry", VIOLET, "D"),
    ]
    timings = [row["measured_ms"] for cohort in cohorts.values() for row in cohort["rows"]]
    limit = 5 * (int(max(timings) / 5) + 1)
    threshold = data["max_median_error"]
    ax.fill_between([0, limit], [0, limit * (1 - threshold)], [0, limit * (1 + threshold)],
                    color=GRID, alpha=0.6, label=f"Within {threshold:.0%} of measured")
    ax.plot([0, limit], [0, limit], color=INK2, linewidth=1.4 if mobile else 2.1)
    size = 28 if mobile else 135
    for protocol, model, label, color, marker in series:
        rows = [row for row in cohorts.get(protocol, {}).get("rows", []) if row["model"] == model]
        if rows:
            ax.scatter([r["measured_ms"] for r in rows], [r["predicted_ms"] for r in rows],
                       color=color, label=label, s=size, marker=marker)
    ax.set(xlim=(0, limit), ylim=(0, limit), xlabel="Measured decode step (ms)", ylabel="Predicted decode step (ms)")
    ax.set_aspect("equal", adjustable="box")
    ax.grid(color=GRID)
    ax.legend(loc="upper left", handletextpad=0.3, borderaxespad=0.4)


def sensitivity_chart(ax, mobile):
    data = json.loads((RESULTS / "bandwidth_sensitivity.json").read_text())
    rows = [row for row in data["rows"] if row["result"] is not None]
    shares = [row["assumed_eta_mem"] for row in rows]
    ratios = [row["result"]["four_year"] for row in rows]
    labels = [f"{share:.0%}" for share in shares]
    bars = ax.bar(labels, ratios, color=[RED if row["scenario"] != "reference" else BLUE for row in rows], width=0.52)
    for bar, ratio in zip(bars, ratios):
        ax.annotate(f"{ratio:.2f}×", (bar.get_x() + bar.get_width() / 2, ratio),
                    xytext=(0, 4), textcoords="offset points", ha="center", color=INK)
    ax.set(xlabel="Assumed bandwidth efficiency", ylabel="Chassis ÷ HGX B300\nTokens per four-year dollar", ylim=(0, 1.08))
    ax.yaxis.set_major_formatter("{x:.1f}×")
    ax.axhline(1, color=INK2, linewidth=1.4 if mobile else 2.1)
    ax.grid(axis="y", color=GRID)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chart", choices=("timing", "sensitivity"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--mobile", action="store_true")
    args = parser.parse_args()

    apply()
    if args.mobile:
        plt.rcParams.update({"font.size": 11, "axes.labelsize": 12, "legend.fontsize": 9,
                             "xtick.labelsize": 11, "ytick.labelsize": 11})
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["svg.hashsalt"] = f"decode-chassis-h100-{args.chart}"
    fig, ax = plt.subplots(figsize=(4.4, 4.1) if args.mobile else (12.8, 8.5), layout="constrained")
    chart = timing_chart if args.chart == "timing" else sensitivity_chart
    chart(ax, args.mobile)
    fig.savefig(args.output, dpi=180, metadata={"Date": None} if args.output.suffix == ".svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    main()
