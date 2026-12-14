"""EXP41 figure: GB300 NVL72 rack, HGX B300 server and the two chassis leaders on three single quantities, each the
geometric mean over the four search workloads at 35 tokens/s per user: tokens/s per $1M of four-year cost, tokens/s
per 48U rack, and joules per token.

Reads results/EXP41/analysis.json (tools/exp41_rack.py [model, measured InferenceX frontier, sim correction]).
Run: python3 -B deck_figs/exp41_rack.py
"""
import json

import numpy as np

from style import BLUE, INK2, ORANGE, ORANGE_L, RES, VIOLET, apply, plt, save

A = json.loads((RES / "EXP41" / "analysis.json").read_text())
G = A["systems_gm"]
SYS = [("nvl72", "GB300 NVL72 (72 GPUs per rack)", ORANGE), ("b300", "HGX B300 server (4 × 8U per rack)", ORANGE_L),
       ("gddr7_switch", "GDDR7 chassis (4 × 10U per rack)", BLUE), ("custom_torus", "custom-DRAM chassis (4 × 10U)", VIOLET)]


def fig_rack():
    """r37 (visual B M4, m9): sized for ~1500 px display width (16 in), text >= 20 pt (~26 px on the slide), each
    quantity named once in a one-line panel title; value labels clear of the price whiskers."""
    from matplotlib.patches import Patch
    apply()
    fig, axs = plt.subplots(1, 3, figsize=(16, 5.0), gridspec_kw={"wspace": 0.28})
    x = np.arange(len(SYS))
    panels = [("tok_s_per_musd_4yr", "tokens/s per $1M of four-year cost", 1e-3, "{:.0f}k", "{:.0f}k"),
              ("tok_s_per_rack", "tokens/s per 48U rack", 1e-3, "{:.0f}k", "{:.0f}k"),
              ("j_per_token", "energy per token, joules", 1.0, "{:.2f}", "{:.1f}")]
    for ax, (f, lab, sc, fmt, tfmt) in zip(axs, panels):
        vals = [G[n][f] * sc for n, *_ in SYS]
        ax.bar(x, vals, 0.72, color=[c for *_, c in SYS], edgecolor=[ORANGE, ORANGE, BLUE, VIOLET], linewidth=2)
        top = max(vals)
        heads = list(vals)
        if f == "tok_s_per_musd_4yr":   # price band low-high for the two GPU systems
            for i, n in enumerate(("nvl72", "b300")):
                lo, hi = G[n]["tok_s_per_musd_4yr_high"] * sc, G[n]["tok_s_per_musd_4yr_low"] * sc
                ax.plot([i, i], [lo, hi], color="#14213D", lw=3)
                heads[i] = max(hi, top * 1.0)
        for xi, v, h in zip(x, vals, heads):
            ax.text(xi, h + top * 0.04, fmt.format(v), ha="center", va="bottom", fontsize=22, color=INK2)
        ax.set_xticks([])               # systems named in the shared legend (colour = system)
        ax.set_title(lab, fontsize=22, color="#0b0b0b", pad=10)
        ax.set_ylim(0, top * 1.22)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _p, t=tfmt: t.format(v) if v else "0"))
        ax.tick_params(axis="y", labelsize=21)
    fig.legend(handles=[Patch(facecolor=c, edgecolor=e, linewidth=2, label=s)
                        for (_, s, c), e in zip(SYS, [ORANGE, ORANGE, BLUE, VIOLET])],
               loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=22, frameon=False,
               columnspacing=2.0, handlelength=1.4)
    fig.subplots_adjust(left=0.055, right=0.99, bottom=0.03, top=0.70)
    fig.savefig(__import__("style").OUT / "exp41_rack.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    fig_rack()
