"""Four-year value of the custom-memory survivor when its logic die is split into chiplets (EXP27)."""

import argparse
import json
from pathlib import Path

from style import BLUE, BLUE_L, GRID, INK, INK2, ORANGE, RED, RES, SURFACE, apply, plt


def plot(output: Path, mobile: bool) -> None:
    src = json.loads((RES / "EXP27/analysis.json").read_text())
    apply()
    size = 12 if mobile else 24
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "decode-chiplet-split",
                         "font.size": size, "axes.labelsize": size, "xtick.labelsize": size})
    rows = [("One die, 1,053 mm² (over the field)", "monolithic_1053_OS"),
            ("2 chiplets × 468 mm², organic", "split2_OS_468"),
            ("4 chiplets × 263 mm² (2×2), organic", "split4_OS_263"),
            ("4 chiplets × 192 mm² (row), organic", "split4_OS_192"),
            ("2 chiplets, silicon interposer", "split2_SI_468")]
    fig, ax = plt.subplots(figsize=(4.75, 4.6) if mobile else (15.6, 6.0))
    for i, (label, key) in enumerate(rows):
        y = len(rows) - 1 - i
        vals = [c[key]["score"] for v in src["variants"].values() for c in v.values() if key in c]
        mid = src["variants"]["ours_mid"]["d2d_0.1"][key]["score"]
        col = ORANGE if key.startswith("mono") else BLUE
        ax.plot([min(vals), max(vals)], [y, y], color=BLUE_L if col == BLUE else "#fadccd", lw=10 if not mobile else 6,
                solid_capstyle="butt")
        ax.plot([mid], [y], "o", color=col, ms=12 if not mobile else 7)
        ax.text(0.505, y + 0.32, label, color=INK, va="center", fontsize=size)
        ax.text((max(vals) if max(vals) < 0.733 or max(vals) > 0.742 else 0.742) + 0.004, y, f"{mid:.2f}", color=INK, va="center")
    ax.axvline(0.739, color=INK2, lw=1.5)
    ax.text(0.737, len(rows) - 0.35, "as searched 0.74", color=INK2, fontsize=size * 0.85, ha="right")
    ax.axvline(0.70, color=RED, lw=1.5, ls=":")
    ax.text(0.702, -0.75, "rescue line 0.70", color=RED, fontsize=size * 0.85)
    ax.set(xlim=(0.5, 0.8), ylim=(-0.95, len(rows) - 0.1), yticks=[],
           xlabel="Tokens per four-year dollar, chassis ÷ HGX B300")
    ax.grid(axis="x", color=GRID)
    ax.tick_params(axis="x", colors=INK2)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.set_facecolor(SURFACE)
    fig.subplots_adjust(left=0.05 if mobile else 0.03, right=0.94 if mobile else 0.97, top=0.97, bottom=0.16 if not mobile else 0.13)
    fig.savefig(output, dpi=200, metadata={"Date": None} if output.suffix == ".svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--mobile", action="store_true")
    a = p.parse_args()
    plot(a.output, a.mobile)
