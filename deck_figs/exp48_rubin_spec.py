"""EXP48 addendum figure (15 Dec): the chassis against a modelled HGX Rubin NVL8 with speculative decoding on both sides,
tokens per four-year $ with HGX Rubin = 1 (bars at mid inputs; whiskers over Rubin bandwidth, FP8, price and power). Qwen3 at
the primary B300 reference (Qwen family's own uplift x1.33), drafts at acceptance 0.6 on both sides (results/EXP48/rubin_spec.json);
R1 from results/EXP48/rubin.json (its multi-token head was always on both sides). The HGX B300 on the same scale.
[model, estimate]  Run: python3 -B deck_figs/exp48_rubin_spec.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, ORANGE_L, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L), ("hbm3e", "HBM3E per chip", HBM), ("gddr7_fanout", "GDDR7 via chiplets", BLUE)]
GROUPS = [("coding", "Qwen3 coding\n(5.8k in)"), ("chat", "Qwen3 chat\n(2.2k in)"), ("r1", "DeepSeek-R1\n(9–14k in)")]


def main(name="exp48_rubin_spec"):
    apply()
    s = json.loads((RES / "EXP48" / "rubin_spec.json").read_text())
    d = json.loads((RES / "EXP48" / "rubin.json").read_text())
    I = d["inputs"]
    c_b = I["b300_price"] + I["b300_kw"] * I["per_kw_4yr"]
    c_r = I["b300_price"] * I["price_x"]["mid"] + I["kw"]["mid"] * I["per_kw_4yr"]
    ts, t0 = s["tokens"]["bw_mid|fp8_mid"], d["tokens"]["bw_mid|fp8_mid"]
    fig, ax = plt.subplots(figsize=(15.5, 5.4))
    w = 0.19
    for gi, (k, lab) in enumerate(GROUPS):
        if k == "r1":
            ratio = (t0["r1|conv"]["ratio"] * t0["r1|tool"]["ratio"]) ** 0.5
            get = lambda f: (d["designs"][f]["mid"]["r1"], *d["designs"][f]["band"]["r1"])
        else:
            ratio = ts[k]["ratio"]
            get = lambda f, k=k: (s["designs"][f]["mid"][f"{k}_primary"], *s["designs"][f]["band"][f"{k}_primary"])
        b300 = c_r / (ratio * c_b)
        for j, (f, flab, col) in enumerate(FAMS):
            v, lo, hi = get(f)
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
    ax.set_xticks(list(range(n)) + [n - 0.15], [g[1] for g in GROUPS] + ["HGX Rubin\n(modelled)"], fontsize=20)
    ax.set_ylabel("tokens per four-year $\n(HGX Rubin = 1)", fontsize=22)
    ax.set_ylim(0, 1.75)
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=c, edgecolor=HBM if "hbm" in f else BLUE, linewidth=2, label=l) for f, l, c in FAMS] +
              [Patch(facecolor=ORANGE_L, edgecolor=ORANGE, linewidth=2, label="HGX B300")],
              loc="upper right", fontsize=19, ncol=4, frameon=False, handlelength=1.2, columnspacing=1.0)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.24)
    fig.text(0.07, 0.01, "drafts on both sides · bars at 250 GB · whiskers: 162 combinations of Rubin bandwidth, FP8, HBM 250–288 GB, price, power",
             fontsize=20, color=INK2)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
