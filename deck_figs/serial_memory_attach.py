"""Compare modeled memory interface edge and streaming bandwidth at fixed capacity."""
import argparse
import json
from pathlib import Path

from style import BLUE, BLUE_L, GRID, INK, INK2, RES, TEAL, apply, plt


LABELS = {
    "direct_ddr5": "Direct DDR5",
    "cxl_gen5": "CXL Gen5",
    "cxl_gen6": "CXL Gen6",
    "omi_power10": "Buffered DDR4",
}
COLORS = (INK2, BLUE_L, BLUE, TEAL)
WINDOW_SERIES = (
    ("cxl_gen6", "CXL Gen6", BLUE, "o", "-"),
    ("omi_power10", "Buffered DDR4", TEAL, "^", "-."),
    ("cxl_gen5", "CXL Gen5", INK2, "s", "--"),
)


def panel(ax, rows, field, xlabel, formatter, ticks, show_names=True):
    values = [row[field] for row in rows]
    pos = range(len(rows))
    bars = ax.barh(pos, values, height=0.55, color=COLORS)
    ax.set(yticks=list(pos), yticklabels=list(LABELS.values()) if show_names else [""] * len(rows),
           xlabel=xlabel, xticks=ticks, xlim=(0, ticks[-1] * 1.2))
    ax.invert_yaxis()
    ax.tick_params(axis="y", length=0, pad=10)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color=GRID)
    for bar, val in zip(bars, values):
        ax.annotate(formatter(val), (val, bar.get_y() + bar.get_height() / 2), xytext=(7, 0),
                    textcoords="offset points", va="center", color=INK)


def window_chart(fig, result, mobile):
    ax = fig.subplots()
    for key, label, color, marker, linestyle in WINDOW_SERIES:
        rows = [row for name, row in result["sensitivity"][key].items() if name.startswith("window_")]
        kib = [row["port"]["window_bytes"] / 1024 for row in rows]
        bandwidth = [row["attained_tbs_box"] for row in rows]
        port = rows[-1]["port"]
        knee_kib = port["unconstrained_gbs"] * port["rtt_ns"] / 1024
        curve_kib = sorted({min(kib), max(kib), min(max(kib), max(min(kib), knee_kib))})
        curve_rate = [bandwidth[-1] * min(x / knee_kib, 1) for x in curve_kib]
        ax.plot(curve_kib, curve_rate, color=color, linestyle=linestyle, label=label,
                linewidth=2.5 if mobile else 4)
        ax.plot(kib, bandwidth, color=color, marker=marker, linestyle="none", markersize=7 if mobile else 10)
    ax.set(xticks=kib, xticklabels=[f"{x:g}" for x in kib], ylim=(0, 3),
           ylabel="Bandwidth (TB/s)", xlabel="Read window per endpoint (KiB)")
    ax.grid(axis="y", color=GRID)
    ax.legend(loc="lower right", fontsize=14 if mobile else 24)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mobile", action="store_true")
    parser.add_argument("--windows", action="store_true")
    args = parser.parse_args()
    result = json.loads((RES / "EXP23" / "comparison.json").read_text())
    rows = [result["pairs"][key] for key in LABELS]
    apply()
    plt.rcParams["svg.fonttype"] = "none"
    if args.mobile:
        plt.rcParams.update({"font.size": 17, "axes.labelsize": 18, "xtick.labelsize": 16, "ytick.labelsize": 17})
    if args.windows:
        fig = plt.figure(figsize=(5.5, 4.4) if args.mobile else (13, 4.8), layout="constrained")
        fig.get_layout_engine().set(w_pad=0.2, h_pad=0.2)
        window_chart(fig, result, args.mobile)
    else:
        if args.mobile:
            fig, (edge, bw) = plt.subplots(2, 1, figsize=(5.5, 6.1), layout="constrained")
        else:
            fig, (edge, bw) = plt.subplots(1, 2, figsize=(16.7, 4.7), layout="constrained")
        panel(edge, rows, "memory_edge_mm_per_chip", "Memory edge per chip (mm)",
              lambda v: f"{v:g}", [0, 20, 40, 60])
        panel(bw, rows, "attained_tbs_box", "Chassis bandwidth (TB/s)",
              lambda v: f"{v:.2f}", [0, 1, 2, 3], show_names=args.mobile)
    meta = {"Date": None} if args.output.suffix == ".svg" else None
    fig.savefig(args.output, dpi=200, metadata=meta)
    plt.close(fig)


if __name__ == "__main__":
    main()
