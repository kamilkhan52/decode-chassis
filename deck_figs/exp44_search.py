"""EXP44 figure: the fifth discovery search (OpenEvolve on evaluator v5.7). For each island family, bars of decode tokens
per four-year dollar with the HGX B300 = 1: the seed (light), the search's best (mid) and, where the AISim hook replayed
the family, DeepSeek-R1 on real traffic (dark). Reads results/EXP44/analysis.json (tools/exp44_analyze.py) [model, sim].
Run: python3 -B deck_figs/exp44_search.py
"""
import json

from style import HBM, BLUE, INK, INK2, LIGHT, ORANGE, RES, apply, plt, save

A = json.loads((RES / "EXP44" / "analysis.json").read_text())
ROWS = [("hbm3e", "HBM3E\n(niche to\nHBM4)", HBM), ("hbm4", "HBM4", HBM), ("gddr7_fanout:>32", "chiplets\n> 32 dev.", BLUE),
        ("gddr7_fanout:<=32", "chiplets\n≤ 32 dev.\n(no replay)", BLUE), ("gddr7", "GDDR7\non chip", BLUE)]
HOOK_FAMILY = {"hbm3e": "hbm3e", "hbm4": "hbm4", "gddr7_fanout:>32": "gddr7_fanout", "gddr7_fanout:<=32": None,
               "gddr7": "gddr7"}


def main(name="exp44_search"):
    apply()
    fig, ax = plt.subplots(figsize=(14.0, 5.0))
    w = 0.28
    for i, (k, lab, col) in enumerate(ROWS):
        t = A["test1"].get(k, {})
        hb = A.get("hook_best", {}).get(HOOK_FAMILY[k] or "", {})
        vals = [(A["seeds"][k]["v57"], 0.3), (t.get("best_v57"), 0.65), (hb.get("corrected_r1"), 1.0)]
        for j, (v, alpha) in enumerate(vals):
            if not v:
                continue
            ax.bar(i + (j - 1) * w, v, w * 0.92, color=col, alpha=alpha, edgecolor=col, linewidth=2)
            if j == 1:      # search best sits beside a near-equal seed: write its gain above the pair instead
                ax.text(i, v / 2, f"+{(v / vals[0][0] - 1) * 100:.1f} %", ha="center", va="center", rotation=90,
                        fontsize=19, color="white", fontweight="bold")
                continue
            ax.text(i + (j - 1) * w, v + 0.02, f"{v:.2f}", ha="center", va="bottom", fontsize=19, color=INK)
    n = len(ROWS)
    ax.bar(n, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE, linewidth=2)
    ax.text(n, 1.02, "1.00", ha="center", va="bottom", fontsize=19, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n], [r[1] for r in ROWS] + ["HGX\nB300"], fontsize=21)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=24)
    ax.set_ylim(0, 1.42)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=INK2, alpha=0.3, label="seed (grid best)"),
                       Patch(facecolor=INK2, alpha=0.65, label="search best"),
                       Patch(facecolor=INK2, alpha=1.0, label="DeepSeek-R1, real traffic")],
              loc="upper right", fontsize=20, ncol=3, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
