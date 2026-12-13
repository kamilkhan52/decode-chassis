"""EXP63 figure (12 Dec): Llama-3.1-70B, speculative decoding on both sides (alpha 0.708), tokens per four-year $ with the
HGX B300 = 1, at 35 and 50 tok/s per user, three per-chip families. Bar (family colour): against the Llama-calibrated B300 (EXP52
central, the primary reading); orange dashed tick with its value: against the GPU-favourable bound (R1's uplift borrowed). Whiskers: alpha 0.6-0.8.
Data results/EXP63/llama50_spec.json (tools/exp63_llama50_spec.py).
Run: python3 -B deck_figs/exp63_llama_speed.py
"""
import json

from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import matplotlib.patheffects as pe

from style import BLUE, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L), ("hbm3e", "HBM3E per chip", HBM), ("gddr7_fanout", "GDDR7 via chiplets", BLUE)]
TRS = [("bltraceA", "chat"), ("blcoder", "coding")]


def main(name="exp63_llama_speed"):
    # r30: bars in each family's colour (HBM4 light plum, HBM3E dark plum, GDDR7 blue) against the Llama-calibrated B300 (the
    # primary reading, EXP65 ruling); the R1-uplift bound is an orange dashed tick with its value, as on qwen_hbm.
    apply()
    c = json.loads((RES / "EXP63" / "llama50_spec.json").read_text())["cells"]
    fig, ax = plt.subplots(figsize=(16.0, 6.4))
    w, ticks, labs = 0.46, [], []
    halo = [pe.withStroke(linewidth=7.5, foreground="white")]
    for fi, (f, fl, col) in enumerate(FAMS):
        ec = BLUE if col == BLUE else HBM
        tc = INK if col == HBM_L else "white"
        for ui, u in enumerate((35, 50)):
            xc = fi * 2.6 + ui * 1.05
            ticks.append(xc); labs.append(f"{u} tok/s\nper user")
            for ti, (tr, tl) in enumerate(TRS):
                x = xc + (ti - 0.5) * w
                m = c[f"{f}|{tr}|u{u}|a0.708"]
                lo = [c[f"{f}|{tr}|u{u}|a{a}"] for a in (0.6, 0.8)]
                hat = "//" if tr == "blcoder" else None
                ax.bar(x, m["central_spec"], w * 0.92, color=col, edgecolor=ec if col == HBM_L else "white", lw=1.5,
                       hatch=hat, zorder=2)
                b = m["bound_spec"]
                ax.plot([x - w * 0.44, x + w * 0.44], [b, b], color=ORANGE, lw=5, ls=(0, (2, 1)), dash_capstyle="butt",
                        zorder=4, path_effects=halo)
                ax.text(x, b - 0.05, f"{b:.2f}", ha="center", va="top", fontsize=22, color=tc, zorder=5,
                        bbox=dict(boxstyle="square,pad=0.03", fc=col, ec="none"))   # below the tick, clear of the 1.0 line
                cs = [v["central_spec"] for v in lo]
                ax.plot([x, x], [min(cs), max(cs)], color=INK, lw=2, zorder=4)
                ax.text(x, max(cs) + 0.03, f"{m['central_spec']:.2f}", ha="center", va="bottom", fontsize=22,
                        color=INK)
        ax.text(fi * 2.6 + 0.525, 2.02, fl, ha="center", va="bottom", fontsize=24, color=INK, weight="semibold")
    ax.axhline(1.0, color=ORANGE, lw=3, zorder=1)
    ax.set_xticks(ticks, labs, fontsize=22)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 2.25)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.tick_params(axis="y", labelsize=22)
    ax.grid(axis="y", color=LIGHT, lw=1, zorder=0)
    ax.legend([Patch(facecolor="white", edgecolor=INK2), Patch(facecolor="white", edgecolor=INK2, hatch="//"),
               Line2D([], [], color=INK, lw=2), Line2D([], [], color=ORANGE, lw=5, ls=(0, (2, 1))),
               Line2D([], [], color=ORANGE, lw=3)],
              ["bar: vs Llama-calibrated B300", "hatched: coding (plain: chat)", "whisker: draft acceptance 0.6–0.8",
               "orange dashed: B300 with R1's uplift (GPU-favourable)", "HGX B300 = 1"],
              loc="lower left", fontsize=22, ncol=2, frameon=False, bbox_to_anchor=(-0.1, 1.0), handlelength=1.4,
              labelcolor=INK, columnspacing=1.0, handletextpad=0.5)   # r31: every text >= 22 pt (shown 1,425 px wide)
    save(fig, name)


if __name__ == "__main__":
    main()
