"""Plot the repeat search and package audit from the archived model results."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

from style import BLUE, GRID, INK, ORANGE, RED, RES, VIOLET, apply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="write a PNG or SVG figure")
    parser.add_argument("--mobile", action="store_true", help="stack the labels above bars for a narrow screen")
    args = parser.parse_args()
    root = RES / "EXP14"
    as_run = json.loads((root / "analysis.json").read_text())["verdict"]
    reviewed = json.loads((root / "analysis_v42.json").read_text())
    sensitivity = json.loads((root / "s3_best_survivor.json").read_text())
    gddr = next(row for row in reviewed["rows"] if row["kind"] == "family" and row["family"] == "gddr7")
    design_cost = sensitivity["nre"]["NRE mid $330M"]["5,000 boxes"]
    labels = ["Original leader, package fails", "Best after package check", "With estimated design cost",
              "GDDR7 alone", "Best with two memory types"]
    values = [as_run["best"], reviewed["verdict"]["best"], design_cost, gddr["search"],
              reviewed["verdict"]["second_memory"]["best_two"]]

    apply()
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["svg.hashsalt"] = "decode-chassis-search-feasibility"
    fig, ax = plt.subplots(figsize=(4.3, 4.9) if args.mobile else (16.4, 5.9), layout="constrained")
    positions = range(len(labels))
    bars = ax.barh(positions, values, color=[RED, VIOLET, VIOLET, BLUE, BLUE], height=0.23 if args.mobile else 0.6)
    bars[0].set(facecolor="none", edgecolor=RED, linewidth=2.5, hatch="///")
    bars[2].set(alpha=0.65)
    ax.axvline(1, color=ORANGE, linestyle="--", linewidth=2.5)
    ax.set_xlim(0, 1.09)
    ax.set_xticks([0, 0.5, 1] if args.mobile else [0, 0.25, 0.5, 0.75, 1])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda tick, _: f"{tick:g}×"))
    ax.grid(axis="x", color=GRID)
    ax.tick_params(axis="y", length=0, pad=12, labelcolor=INK)
    if args.mobile:
        ax.set_ylim(4.3, -0.6)
        ax.set_yticks([])
        ax.set_xlabel("Chassis ÷ HGX B300\nDecode tokens per four-year dollar", fontsize=12)
        ax.tick_params(axis="x", labelsize=12)
        for position, label, value in zip(positions, labels, values):
            ax.text(0, position - 0.2, f"{label} · {value:.2f}×", color=INK, fontsize=12)
    else:
        ax.invert_yaxis()
        ax.set_yticks(list(positions), labels)
        ax.set_xlabel("Chassis ÷ HGX B300 · decode tokens per four-year dollar")
        label_desktop_bars(ax, bars, values, fig.get_facecolor())
    fig.savefig(args.output, dpi=200, metadata={"Date": None} if args.output.suffix == ".svg" else None)
    plt.close(fig)


def label_desktop_bars(ax, bars, values, background):
    ax.text(values[0] - 0.016, bars[0].get_y() + bars[0].get_height() / 2, f"{values[0]:.2f}×",
            ha="right", va="center", fontsize=27, color=RED,
            bbox={"facecolor": background, "edgecolor": "none", "pad": 3})
    for bar, value in zip(bars[1:], values[1:]):
        ax.text(value + 0.014, bar.get_y() + bar.get_height() / 2, f"{value:.2f}×",
                color=INK, va="center", fontsize=27)


if __name__ == "__main__":
    main()
