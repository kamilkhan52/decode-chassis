"""Compare measured GPU compute-die silicon with LLMCompass's area split (EXP26)."""

import argparse
import json
from pathlib import Path

from matplotlib.patches import Patch

from style import AMBER, BLUE, BLUE_L, GRID, INK, INK2, ORANGE, RES, SURFACE, VIOLET, apply, plt


def plot(output: Path, mobile: bool) -> None:
    src = json.loads((RES / "EXP26/analysis.json").read_text())
    apply()
    size = 12 if mobile else 26
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "decode-llmcompass-area",
                         "font.size": size, "axes.labelsize": size, "xtick.labelsize": size})
    fig, ax = plt.subplots(figsize=(4.75, 4.4) if mobile else (15.6, 5.4))
    measured_color = "#bac5cc"
    groups = [
        ("SM cores, incl. tensor units", BLUE, ("cores", "tensor_memory_sram")),
        ("L2 cache and on-chip network", BLUE_L, ("l2_global_buffer", "on_chip_crossbar")),
        ("Memory and link interfaces", VIOLET,
         ("hbm_phy", "hbm_controller", "nvlink_phy", "nvlink_controller", "pcie_phy", "pcie_controller")),
    ]
    labels = {"H100": "H100 (one die)", "B300": "B300 (two dies, proxy layout)"}
    for idx, tgt in enumerate(("H100", "B300")):
        y = 2.6 - 1.37 * idx
        meas = src["targets"][tgt]["measured_mm2"]
        cen = src["results"][tgt]["central"]
        dies = cen["dies"]
        errs = [r["error"] for r in src["results"][tgt].values()]
        ax.text(0, y + 0.37, labels[tgt], color=INK, va="center", weight="bold")
        ax.barh(y, meas, height=0.21, color=measured_color)
        ax.text(meas + 20, y, f"{meas:,.0f}", color=INK, va="center")
        # ±20 % admission band around the measured outline
        ax.fill_betweenx([y - 0.45, y - 0.17], meas * 0.8, meas * 1.2, color="#f6d3d2", zorder=0, lw=0)
        left = 0.0
        for _, shade, keys in groups:
            v = dies * sum(cen["per_die_mm2"][k] for k in keys)
            ax.barh(y - 0.31, v, height=0.21, left=left, color=shade)
            left += v
        txt = f"{left:,.0f}  ({cen['error']*100:+.0f}%)" if mobile else \
            f"{left:,.0f}  ({cen['error']*100:+.0f}%; cases {min(errs)*100:+.0f} to {max(errs)*100:+.0f}%)"
        ax.text(max(left, meas * 1.2) + 20, y - 0.31, txt, color=ORANGE if abs(cen["error"]) > 0.2 else INK, va="center")
    handles = [Patch(color=measured_color, label="Measured silicon")]
    handles.extend(Patch(color=s, label=l) for l, s, _ in groups)
    fig.legend(handles=handles, fontsize=size, loc="upper left", bbox_to_anchor=(0.055, 0.98),
               ncol=1 if mobile else 2, handlelength=1, columnspacing=0.8, borderaxespad=0, frameon=False)
    top = 2900 if mobile else 3400
    ax.set(xlim=(0, top), ylim=(0.62, 3.32), yticks=[], xlabel="Silicon area (mm²); pink band = ±20% limit")
    ax.grid(axis="x", color=GRID)
    ax.tick_params(axis="x", colors=INK2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.set_facecolor(SURFACE)
    fig.subplots_adjust(left=0.055, right=0.98, top=0.66 if mobile else 0.72, bottom=0.18)
    metadata = {"Date": None} if output.suffix == ".svg" else None
    fig.savefig(output, dpi=200, metadata=metadata)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mobile", action="store_true")
    args = parser.parse_args()
    plot(args.output, args.mobile)
