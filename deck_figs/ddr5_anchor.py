"""Plot the EPYC hardware anchor and Ramulator replay from the saved EXP24 results."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


ROOT = Path(__file__).resolve().parents[1]
CASES = (
    ("MLC all reads", "read", "Read-only stream"),
    ("MLC Triad-like", "non_temporal", "Two reads, one streaming write"),
    ("STREAM Triad", "write_allocate", "STREAM with write allocation"),
)


def plot(output, mobile):
    source = json.loads((ROOT / "results/EXP24/analysis.json").read_text())
    epyc = {
        (row["benchmark"], row["store_policy"]): row
        for row in source["comparisons"]
        if row["host"] == "EPYC 9575F"
    }
    paper, ink = "#fbfbf8", "#14213d"
    measured, simulated = "#bccbd6", "#2165a1"
    matplotlib.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["IBM Plex Sans", "DejaVu Sans"],
        "svg.fonttype": "none",
        "svg.hashsalt": "decode-ddr5-anchor-mobile" if mobile else "decode-ddr5-anchor",
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "text.color": ink,
    })
    fig, ax = plt.subplots(figsize=(4.95, 4.35) if mobile else (12.0, 5.4))
    fig.set_facecolor(paper)
    ax.set_facecolor(paper)
    size = 13 if mobile else 24
    for index, (benchmark, policy, label) in enumerate(CASES):
        center = 3.3 - 1.2 * index
        row = epyc[benchmark, policy]
        ax.text(0, center + 0.37, label, va="center", fontsize=size, weight="semibold")
        for y, key, color in [
            (center, "measured_gb_s", measured),
            (center - 0.32, "simulated_gb_s", simulated),
        ]:
            rate = row[key]
            ax.barh(y, rate, height=0.21, color=color, zorder=3)
            ax.text(rate + 7, y, f"{rate:.0f}", va="center", fontsize=size)
    ax.legend(
        handles=[Patch(facecolor=measured, label="Measured on EPYC"),
                 Patch(facecolor=simulated, label="Ramulator replay")],
        loc="upper left", bbox_to_anchor=(0, 1.20), borderaxespad=0, ncol=2,
        fontsize=size, frameon=False, handlelength=1.0, columnspacing=1.1,
    )
    ax.set(xlim=(0, 450), ylim=(0.4, 3.95), xlabel="Reported payload bandwidth (GB/s)",
           xticks=range(0, 401, 100), yticks=[])
    ax.set_xlabel(ax.get_xlabel(), fontsize=size)
    ax.tick_params(axis="x", labelsize=size, length=0, pad=6)
    ax.grid(axis="x", color="#e0e4e5", zorder=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.subplots_adjust(left=0.045, right=0.97, top=0.82, bottom=0.18)
    metadata = {"Date": None} if output.suffix == ".svg" else None
    fig.savefig(output, dpi=180, facecolor=paper, metadata=metadata)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mobile", action="store_true")
    args = parser.parse_args()
    plot(args.output, args.mobile)
