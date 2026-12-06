"""Custom memory against the GDDR7 leader once the independent review's package corrections are rules (EXP29), and
with split logic (EXP30). Reads results/EXP29/analysis.json, results/EXP30/analysis.json and
results/EXP14/s3_best_survivor.json; nothing is typed in by hand.
"""

import argparse
import json
from pathlib import Path

from style import BLUE, BLUE_L, GRID, INK, INK2, ORANGE, ORANGE_L, RED, RES, SURFACE, apply, plt


def plot(output: Path, mobile: bool) -> None:
    a = json.loads((RES / "EXP29/analysis.json").read_text())
    old = json.loads((RES / "EXP14/s3_best_survivor.json").read_text())
    old_score = next(r["v42"] for r in a["archive_rows"] if r["family"] == "custom_dram:standard")
    b, g = a["best_custom_v5"], a["gddr7_leader"]
    cs, gs = b["score"]["combined_score"], g["score"]["combined_score"]
    c_nre, g_nre = b["nre"]["NRE mid $330M"]["5,000 boxes"], g["nre"]["NRE mid $200M"]["5,000 boxes"]
    c_c7 = b["c7"]["custom_priced_from_gddr7_basis"]["combined_score"]
    g_c7 = g["c7"]["gddr7_priced_on_ddr5_area_basis"]["combined_score"]
    d = b["design"]
    sp = json.loads((RES / "EXP30/analysis.json").read_text())["best_by_split"]["2x2"]
    ss, s_nre, spt = sp["score"]["combined_score"], sp["nre"]["NRE mid $330M"]["5,000 boxes"], sp["point"]
    apply()
    size = 12 if mobile else 24
    small = size * 0.85
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "decode-evaluator-v5",
                         "font.size": size, "axes.labelsize": size, "xtick.labelsize": size})
    fig, ax = plt.subplots(figsize=(4.75, 5.4) if mobile else (15.6, 7.0))
    rows = [(f"Custom memory, corrected rules ({d['units_per_chip']} dies × {d['chips']} chips, "
             f"{d['device']['link_rate_gts']} GT/s)" if not mobile else
             f"Custom memory, corrected rules ({d['units_per_chip']} × {d['chips']})",
             cs, c_nre, c_c7, BLUE, BLUE_L),
            (f"Custom memory, logic split into 4 chiplets ({spt['units']} dies × {spt['chips']} chips)" if not mobile else
             f"Custom memory, 4 chiplets ({spt['units']} × {spt['chips']})", ss, s_nre, None, BLUE, BLUE_L),
            ("GDDR7 leader (commodity memory, unchanged)", gs, g_nre, g_c7, ORANGE, ORANGE_L)]
    lw = 6 if mobile else 10
    for i, (label, s, n, c7, col, light) in enumerate(rows):
        y = 2 - i
        if c7 is not None:
            ax.plot([min(s, c7), max(s, c7)], [y, y], color=light, lw=lw, solid_capstyle="butt")
        ax.plot([s], [y], "o", color=col, ms=12 if not mobile else 7)
        ax.plot([n], [y], "s", mfc=SURFACE, mec=col, mew=2.5 if not mobile else 1.5, ms=11 if not mobile else 6.5)
        ax.text(0.405, y + 0.3, label, color=INK, va="center", fontsize=size)
        ax.text(s, y - 0.2, f"{s:.2f}", color=col, ha="center", va="top", fontsize=size)
        ax.text(n, y - 0.2, f"{n:.2f}", color=col, ha="center", va="top", fontsize=small)
        if c7 is None:
            continue
        right = c7 > s
        ax.text(c7 + (0.006 if right else -0.006), y, f"{c7:.2f}", color=INK2, ha="left" if right else "right",
                va="center", fontsize=small)
    ax.plot([old_score], [2], "x", color=INK2, ms=14 if not mobile else 8, mew=3 if not mobile else 2)
    ax.text(old_score - 0.01, 1.8, f"as searched {old_score:.2f}\n(now fails reach)", color=INK2, ha="center",
            va="top", fontsize=small)
    ax.axvline(1.10 * gs, color=RED, lw=1.5, ls=":")
    ax.text(1.10 * gs + 0.004, -0.08, f"needed to lead:\n1.10 × GDDR7 = {1.10 * gs:.3f}", color=RED, va="center",
            fontsize=small)
    ax.text(0.405, -0.72 if not mobile else -0.95,
            "● score   □ with mid design cost, 5,000 chassis   bar: other price basis",
            color=INK2, fontsize=small)
    ax.set(xlim=(0.4, 0.8), ylim=(-1.05 if mobile else -0.9, 2.5), yticks=[],
           xlabel="Tokens per four-year dollar, chassis ÷ HGX B300")
    ax.grid(axis="x", color=GRID)
    ax.tick_params(axis="x", colors=INK2)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.set_facecolor(SURFACE)
    fig.subplots_adjust(left=0.04, right=0.97, top=0.97, bottom=0.15 if not mobile else 0.13)
    fig.savefig(output, dpi=200, metadata={"Date": None} if output.suffix == ".svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--mobile", action="store_true")
    a = p.parse_args()
    plot(a.output, a.mobile)
