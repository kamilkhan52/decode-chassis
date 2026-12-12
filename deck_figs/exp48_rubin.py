"""EXP48 figure: the chassis designs against a modelled HGX Rubin NVL8, tokens per four-year $ with HGX Rubin = 1 (bars at
mid inputs; whiskers: the band over Rubin bandwidth, FP8, price and power). The HGX B300 is drawn on the same scale.
Data results/EXP48/rubin.json (tools/exp48_rubin.py). [model, estimate]  Run: python3 -B deck_figs/exp48_rubin.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, ORANGE_L, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L), ("hbm3e", "HBM3E per chip", HBM), ("gddr7_fanout", "GDDR7 via chiplets", BLUE)]
GROUPS = [("qwen3_coding", "qwen3|coding", "Qwen3 coding\n(5.8k in)"), ("qwen3_chat", "qwen3|chat", "Qwen3 chat\n(2.2k in)"),
          ("r1", None, "DeepSeek-R1\n(9–14k in)")]


def main(name="exp48_rubin"):
    apply()
    d = json.loads((RES / "EXP48" / "rubin.json").read_text())
    I = d["inputs"]
    t = d["tokens"]["bw_mid|fp8_mid"]
    c_b = I["b300_price"] + I["b300_kw"] * I["per_kw_4yr"]
    c_r = I["b300_price"] * I["price_x"]["mid"] + I["kw"]["mid"] * I["per_kw_4yr"]
    fig, ax = plt.subplots(figsize=(15.5, 5.4))
    w = 0.19
    for gi, (k, tk, lab) in enumerate(GROUPS):
        ratio = t[tk]["ratio"] if tk else (t["r1|conv"]["ratio"] * t["r1|tool"]["ratio"]) ** 0.5
        b300 = c_r / (ratio * c_b)                     # B300 tokens per four-year $ ÷ Rubin's
        for j, (f, flab, col) in enumerate(FAMS):
            v = d["designs"][f]["mid"][k]
            lo, hi = d["designs"][f]["band"][k]
            x = gi + (j - 1.5) * w
            ax.bar(x, v, w * 0.9, color=col, edgecolor=HBM if "hbm" in f else BLUE, linewidth=2)
            ax.errorbar(x, v, yerr=[[v - lo], [hi - v]], color=INK2, capsize=6, lw=2)
            ax.text(x, hi + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=19, color=INK)
        x = gi + 1.5 * w
        ax.bar(x, b300, w * 0.9, color=ORANGE_L, edgecolor=ORANGE, linewidth=2)
        ax.text(x, b300 + 0.03, f"{b300:.2f}", ha="center", va="bottom", fontsize=19, color=INK)
    n = len(GROUPS)
    ax.bar(n - 0.15, 1.0, w * 1.2, color=ORANGE, edgecolor=ORANGE)
    ax.text(n - 0.15, 1.03, "1.00", ha="center", va="bottom", fontsize=19, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n - 0.15], [g[2] for g in GROUPS] + ["HGX Rubin\n(modelled)"], fontsize=20)
    ax.set_ylabel("tokens per four-year $\n(HGX Rubin = 1)", fontsize=22)
    ax.set_ylim(0, 1.75)
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=c, edgecolor=HBM if "hbm" in f else BLUE, linewidth=2, label=l) for f, l, c in FAMS] +
              [Patch(facecolor=ORANGE_L, edgecolor=ORANGE, linewidth=2, label="HGX B300")],
              loc="upper right", fontsize=19, ncol=4, frameon=False, handlelength=1.2, columnspacing=1.0)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.24)
    fig.text(0.07, 0.01, "whiskers: all 36 combinations of Rubin bandwidth, FP8 rate, price and power", fontsize=21, color=INK2)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
