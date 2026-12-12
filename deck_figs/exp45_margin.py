"""EXP45 review figure: HBM3E per chip on Qwen3-235B real traffic against the seller's margin on the chip and its memory.
Tokens per four-year $ with the HGX B300 = 1 (B300 bar drawn): the design's steady Qwen3 ratio at each margin times the
measured slowest-group adjustment of each qualifying trace (Mooncake chat 2k requests, Bailian coding 8k requests).
Data: results/EXP45/review_margin.json (tools/exp45_margin.py). [model × sim]  Run: python3 -B deck_figs/exp45_margin.py
"""
import json

from style import HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save


def main(name="exp45_margin"):
    apply()
    r = json.loads((RES / "EXP45" / "review_margin.json").read_text())["by_family"]["hbm3e"]
    ms = ["0.0", "0.5", "0.6", "0.65", "0.75"]
    fig, ax = plt.subplots(figsize=(14.0, 5.0))
    w = 0.36
    for i, m in enumerate(ms):
        t = r[m]["traffic"]
        for j, (k, col) in enumerate([("mooncake_chat", HBM_L), ("bailian_coding_8k", HBM)]):
            x = i + (j - 0.5) * w
            ax.bar(x, t[k], w * 0.92, color=col, edgecolor=HBM, linewidth=2)
            ax.text(x, t[k] + 0.02, f"{t[k]:.2f}", ha="center", va="bottom", fontsize=20, color=INK)
    n = len(ms)
    ax.bar(n, 1.0, 0.5, color=ORANGE, edgecolor=ORANGE)
    ax.text(n, 1.02, "1.00", ha="center", va="bottom", fontsize=20, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n], ["at cost", "0.5", "0.6", "0.65", "0.75"] + ["HGX B300"], fontsize=22)
    ax.set_xlabel("seller's margin on the chip and its HBM", fontsize=22)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 1.7)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=HBM_L, edgecolor=HBM, label="Mooncake chat traffic"),
                       Patch(facecolor=HBM, edgecolor=HBM, label="Bailian coding traffic")],
              loc="upper right", fontsize=20, ncol=2, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
