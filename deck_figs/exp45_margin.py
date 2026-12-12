"""EXP45 review figure: the HBM designs on Qwen3-235B real traffic against the seller's margin on the chip and its memory.
Tokens per four-year $ with the HGX B300 = 1 (B300 bar drawn): each design's steady Qwen3 ratio at that margin times its
measured slowest-group adjustments on qualifying traces; solid bar to the lowest, hatched to the highest.
HBM3E: results/EXP45/review_margin.json (Mooncake chat 2k, Bailian coding 8k; tools/exp45_margin.py).
HBM4: results/EXP45/armC_margin.json (Bailian chat and coding 24k; tools/exp45_margin_c.py). [model x sim]
Run: python3 -B deck_figs/exp45_margin.py
"""
import json

from style import HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save


def main(name="exp45_margin"):
    apply()
    e = json.loads((RES / "EXP45" / "review_margin.json").read_text())["by_family"]["hbm3e"]
    f = json.loads((RES / "EXP45" / "armC_margin.json").read_text())["hbm4"]["by_margin"]
    rows = [("HBM3E per chip", HBM, {m: [v["traffic"]["mooncake_chat"], v["traffic"]["bailian_coding_8k"]] for m, v in e.items()}),
            ("HBM4 per chip", HBM_L, {m: list(v["traffic"].values()) for m, v in f.items()})]
    ms = ["0.0", "0.5", "0.6", "0.65", "0.75"]
    fig, ax = plt.subplots(figsize=(14.0, 5.0))
    w = 0.36
    for i, m in enumerate(ms):
        for j, (lab, col, vals) in enumerate(rows):
            lo, hi = min(vals[m]), max(vals[m])
            x = i + (j - 0.5) * w
            ax.bar(x, lo, w * 0.92, color=col, edgecolor=HBM, linewidth=2)
            ax.bar(x, hi - lo, w * 0.92, bottom=lo, color="none", edgecolor=HBM, hatch="//", linewidth=2)
            ax.text(x, hi + 0.03, f"{lo:.2f}–\n{hi:.2f}", ha="center", va="bottom", fontsize=17, color=INK)
    n = len(ms)
    ax.bar(n, 1.0, 0.5, color=ORANGE, edgecolor=ORANGE)
    ax.text(n, 1.03, "1.00", ha="center", va="bottom", fontsize=18, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n], ["at cost", "0.5", "0.6", "0.65", "0.75"] + ["HGX B300"], fontsize=22)
    ax.set_xlabel("seller's margin on the chip and its HBM", fontsize=22)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 3.0)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0, 2.5])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=c, edgecolor=HBM, linewidth=2, label=l) for l, c, _ in rows],
              loc="upper right", fontsize=20, ncol=2, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
