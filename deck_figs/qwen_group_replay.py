"""Draw Qwen attention-group and server-economics results from the paired replay."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from style import BLUE, BLUE_L, GRID, INK2, RES, SURFACE, VIOLET, apply, plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator

DESIGNS = {"gddr7_qwen3": ("GDDR7 chassis", BLUE),
           "custom_qwen3": ("Custom-memory chassis", VIOLET)}
TRACES = {"conv": "Mooncake chat", "tool": "Mooncake tools",
          "bltraceA": "Bailian chat", "blcoder": "Bailian coding"}


def ratio_axis(ax, xlabel, upper, lower=0.0):
    ax.axvline(1.0, color=INK2, linewidth=1.5)
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set(xlabel=xlabel, xlim=(lower, upper))
    ax.xaxis.set_major_locator(MaxNLocator(5))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}×"))


def qualifies(trace, arm):
    return trace["gpu_qualified"] and arm["trace"]["qualified"] and arm["mean"]["qualified"]


def adjustment(result, mobile):
    rows, cols = (2, 1) if mobile else (1, 2)
    size = (4.5, 5.4) if mobile else (16.2, 4.7)
    fig, axes = plt.subplots(rows, cols, figsize=size, layout="constrained", sharex=True)
    fig.get_layout_engine().set(h_pad=0.15, w_pad=0.14)
    traces = result["traces"]
    values = [traces[key][design][mode]["adjustment"] for key in TRACES for design in DESIGNS
              for mode in ("balanced", "slowest")]
    low = min(0.90, min(values)) - 0.055
    high = max(1.10, max(values)) + 0.055
    for ax, (design, (label, color)) in zip(axes, DESIGNS.items()):
        ax.axvspan(0.90, 1.10, color=BLUE_L, alpha=0.48, zorder=0)
        for y, trace in enumerate(TRACES):
            sample = traces[trace]
            row = sample[design]
            balanced, slowest = [row[mode]["adjustment"] for mode in ("balanced", "slowest")]
            qualified = [qualifies(sample, row[mode]) for mode in ("balanced", "slowest")]
            ax.plot([balanced, slowest], [y, y], color=color, alpha=0.55,
                    linestyle="-" if all(qualified) else ":")
            ax.scatter(balanced, y, edgecolor=color, facecolor=SURFACE,
                       alpha=1.0 if qualified[0] else 0.5, zorder=3)
            ax.scatter(slowest, y, edgecolor=color, facecolor=color,
                       alpha=1.0 if qualified[1] else 0.5, zorder=4)
        ratio_axis(ax, "Serving multiplier (chassis ÷ B300)" if ax is axes[-1] or not mobile else "", high, low)
        ax.set(title=label, yticks=range(len(TRACES)), yticklabels=list(TRACES.values()),
               ylim=(len(TRACES) - 0.45, -0.55))
    markers = [Line2D([], [], marker="o", linestyle="", color=INK2, markerfacecolor=SURFACE,
                      label="Even work assumed"),
               Line2D([], [], marker="o", linestyle="", color=INK2, label="Slowest group charged")]
    fig.legend(handles=markers, loc="outside upper center", ncol=1 if mobile else 2)
    return fig


def economics(result, mobile):
    size = (4.5, 3.65) if mobile else (14.8, 4.5)
    fig, ax = plt.subplots(figsize=size, layout="constrained")
    labels = ("Per server", "Per purchase dollar", "Per power-budget watt")
    traces = result["traces"]
    maximum = 1.0
    for number, (design, (label, color)) in enumerate(DESIGNS.items()):
        ratios = [traces[t][design]["slowest"]["projected_ratios"] for t in TRACES
                  if qualifies(traces[t], traces[t][design]["slowest"])]
        values = ([r["throughput"] for r in ratios],
                  [r["per_purchase_dollar"]["mid"] for r in ratios],
                  [r["per_budget_watt"] for r in ratios])
        for y, points in enumerate(values):
            lo, hi = min(points), max(points)
            maximum = max(maximum, hi)
            position = y + (number - 0.5) * 0.34
            ax.plot([lo, hi], [position, position], marker="o", color=color,
                    label=label if y == 0 else None)
    ratio_axis(ax, "Projected goodput ratio (chassis ÷ B300)", maximum + 0.1)
    ax.set(yticks=range(len(labels)), yticklabels=labels, ylim=(2.58, -0.55))
    fig.legend(loc="outside upper center", ncol=1 if mobile else 2)
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figure", choices=("adjustment", "economics"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--mobile", action="store_true")
    args = parser.parse_args()
    apply()
    if args.mobile:
        plt.rcParams.update({"font.size": 12, "axes.labelsize": 12, "axes.titlesize": 13,
                             "xtick.labelsize": 11, "ytick.labelsize": 11, "legend.fontsize": 11,
                             "lines.markersize": 6, "lines.linewidth": 2, "scatter.marker": "o"})
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": f"decode-chassis-qwen-{args.figure}"})
    results = json.loads((RES / "EXP20/analysis.json").read_text())
    longer = json.loads((RES / "EXP20/bailian_extended/analysis.json").read_text())
    results["traces"].update(longer["traces"])
    draw = {"adjustment": adjustment, "economics": economics}[args.figure]
    fig = draw(results, args.mobile)
    fig.savefig(args.output, dpi=180, metadata={"Date": None} if args.output.suffix == ".svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    main()
