"""Compare measured DDR5 die outlines with simulated and scaled CACTI die area."""

import argparse
import json
from pathlib import Path

from matplotlib.patches import Patch

from style import BLUE, GRID, INK, INK2, RES, SURFACE, VIOLET, apply, plt


def plot(output: Path, mobile: bool) -> None:
    source = json.loads((RES / "EXP25/analysis.json").read_text())
    rows = source["cases"][source["primary_case"]]["transfers"]
    apply()
    size = 12 if mobile else 26
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "decode-cacti-area",
                         "font.size": size, "axes.labelsize": size, "xtick.labelsize": size})
    fig, ax = plt.subplots(figsize=(4.75, 4.1) if mobile else (15.6, 5.1))
    measured_color = "#bac5cc"
    components = [
        ("Cells and check bits", BLUE),
        ("Bank circuits", VIOLET),
        ("Die-wide allowance", "#d6d0ed"),
    ]
    top = max(row["central"]["die_mm2"] for row in rows.values())
    for idx, (key, label) in enumerate((("sk_hynix_1b", "SK hynix 1b"), ("micron_1beta", "Micron 1β"))):
        y = 2.6 - 1.37 * idx
        total_measured = source["anchors"][key]["die_mm2"]
        trial = rows[key]
        central = trial["central"]
        areas = [trial["payload_cells_mm2"] + trial["ecc_cells_mm2"],
                 central["bank_circuits_mm2"], central["die_allowance_mm2"]]
        ax.text(0, y + 0.37, label, color=INK, va="center", weight="bold")
        ax.barh(y, total_measured, height=0.21, color=measured_color)
        ax.text(total_measured + 1.5, y, f"{total_measured:.1f}", color=INK, va="center")
        left = 0.0
        for (_, shade), value in zip(components, areas):
            ax.barh(y - 0.31, value, height=0.21, left=left, color=shade)
            left += value
        ax.text(left + 1.5, y - 0.31, f"{central['die_mm2']:.1f}", color=INK, va="center")
    handles = [Patch(color=measured_color, label="Measured whole die")]
    handles.extend(Patch(color=shade, label=label) for label, shade in components)
    fig.legend(handles=handles, fontsize=size, loc="upper left", bbox_to_anchor=(0.055, 0.98),
               ncol=2, handlelength=1, columnspacing=0.8, borderaxespad=0, frameon=False)
    ax.set(xlim=(0, top + 12), ylim=(0.62, 3.32), yticks=[], xlabel="Area (mm²)",
           xticks=range(0, int(top + 20), 10))
    ax.grid(axis="x", color=GRID)
    ax.tick_params(axis="x", colors=INK2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.set_facecolor(SURFACE)
    fig.subplots_adjust(left=0.055, right=0.98, top=0.76 if mobile else 0.72, bottom=0.18)
    metadata = {"Date": None} if output.suffix == ".svg" else None
    fig.savefig(output, dpi=200, metadata=metadata)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mobile", action="store_true")
    args = parser.parse_args()
    plot(args.output, args.mobile)
