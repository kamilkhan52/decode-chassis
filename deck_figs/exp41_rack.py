"""EXP41 figure: GB300 NVL72 rack, HGX B300 server and the two chassis leaders on three single quantities, each the
geometric mean over the four search workloads at 35 tokens/s per user: tokens/s per $1M of four-year cost, tokens/s
per 48U rack, and joules per token.

Reads results/EXP41/analysis.json (tools/exp41_rack.py [model, measured InferenceX frontier, sim correction]).
Run: python3 -B deck_figs/exp41_rack.py
"""
import json

import numpy as np

from style import BLUE, BLUE_L, INK2, ORANGE, ORANGE_L, RES, apply, plt, save

A = json.loads((RES / "EXP41" / "analysis.json").read_text())
G = A["systems_gm"]
SYS = [("nvl72", "GB300\nNVL72", ORANGE), ("b300", "HGX\nB300", ORANGE_L),
       ("gddr7_switch", "GDDR7\nchassis", BLUE), ("custom_torus", "custom\nchassis", BLUE_L)]


def fig_rack():
    apply()
    fig, axs = plt.subplots(1, 3, figsize=(20, 7.4))
    x = np.arange(len(SYS))
    panels = [("tok_s_per_musd_4yr", "tokens/s per $1M\nof four-year cost (thousands)", 1e-3, "{:.0f}k"),
              ("tok_s_per_rack", "tokens/s per 48U rack\n(thousands)", 1e-3, "{:.0f}k"),
              ("j_per_token", "energy per token\n(joules)", 1.0, "{:.2f}")]
    for ax, (f, lab, sc, fmt) in zip(axs, panels):
        vals = [G[n][f] * sc for n, *_ in SYS]
        ax.bar(x, vals, 0.7, color=[c for *_, c in SYS], edgecolor=[ORANGE, ORANGE, BLUE, BLUE], linewidth=2)
        top = max(vals)
        heads = list(vals)
        if f == "tok_s_per_musd_4yr":   # price band low-high for the two GPU systems
            for i, n in enumerate(("nvl72", "b300")):
                lo, hi = G[n]["tok_s_per_musd_4yr_high"] * sc, G[n]["tok_s_per_musd_4yr_low"] * sc
                ax.plot([i, i], [lo, hi], color="#14213D", lw=3)
                heads[i] = hi
        for xi, v, h in zip(x, vals, heads):
            ax.text(xi, h + top * 0.02, fmt.format(v), ha="center", va="bottom", fontsize=26, color=INK2)
        names = [s for _, s, _ in SYS]
        if f == "tok_s_per_rack":       # rack contents
            names = ["NVL72\n72 GPU", "B300\n4 × 8U", "GDDR7\n4 × 10U", "custom\n4 × 10U"]
        ax.set_xticks(x, names, fontsize=21)
        ax.set_ylabel(lab, fontsize=24)
        ax.set_ylim(0, top * 1.18)
    save(fig, "exp41_rack")


if __name__ == "__main__":
    fig_rack()
