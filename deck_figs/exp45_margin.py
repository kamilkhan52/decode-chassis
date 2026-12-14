"""Slide figure (12 Dec): the HBM designs on Qwen3-235B real traffic against the seller's margin on the chip and its memory.
Tokens per four-year $ with the HGX B300 = 1 (B300 bar drawn). Each bar: solid to the Bailian chat value (2.2k tokens in),
hatched to the coding value (5.8k in), length-matched (results/EXP45/length_rescore.json, arm C rows, margin 0.5), scaled to
other margins by the design's steady ratio at that margin ÷ at 0.5 (results/EXP45/armC_margin.json; throughput does not
depend on price, so the scaling is exact for a fixed layout). [model x sim]  Run: python3 -B deck_figs/exp45_margin.py
"""
import json

from style import HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save


def main(name="exp45_margin"):
    apply()
    lm = json.loads((RES / "EXP45" / "length_rescore.json").read_text())["families"]
    mg = json.loads((RES / "EXP45" / "armC_margin.json").read_text())
    ap = json.loads((RES / "EXP47" / "applied.json").read_text())["families"]
    rows = [("HBM4 per chip", HBM_L, "hbm4"), ("HBM3E per chip", HBM, "hbm3e")]
    ms = ["0.0", "0.5", "0.6", "0.65", "0.75"]
    fig, ax = plt.subplots(figsize=(14.0, 5.0))
    w = 0.36
    for i, m in enumerate(ms):
        for j, (lab, col, k) in enumerate(rows):
            sc = mg[k]["by_margin"][m]["steady_qwen3"] / mg[k]["by_margin"]["0.5"]["steady_qwen3"]
            lo = ap[k]["bltraceA"]["applied"] * sc        # EXP47 rule (results/EXP47/applied.json)
            hi = ap[k]["blcoder"]["applied"] * sc
            x = i + (j - 0.5) * w
            ax.bar(x, lo, w * 0.92, color=col, edgecolor=HBM, linewidth=2)
            ax.bar(x, hi - lo, w * 0.92, bottom=lo, color="none", edgecolor=HBM, hatch="//", linewidth=2)
            ax.text(x + (0.05 if j else -0.05), hi + 0.03, f"{lo:.2f}–\n{hi:.2f}", ha="center", va="bottom", fontsize=19, color=INK)
    n = len(ms)
    ax.bar(n, 1.0, 0.5, color=ORANGE, edgecolor=ORANGE)
    ax.text(n, 1.03, "1.00", ha="center", va="bottom", fontsize=18, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n], ["at cost", "0.5", "0.6", "0.65", "0.75"] + ["HGX B300"], fontsize=22)
    ax.set_xlabel("builder's margin on the chip and its HBM", fontsize=22)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 2.9)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0, 2.5])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=c, edgecolor=HBM, linewidth=2, label=l) for l, c, _ in rows] +
              [Patch(facecolor="none", edgecolor=HBM, hatch="//", label="chat → coding traffic")],
              loc="upper right", fontsize=19, ncol=3, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
