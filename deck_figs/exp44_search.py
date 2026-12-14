"""EXP44 figure: the fifth discovery search (OpenEvolve on evaluator v5.7). For each island family, bars of decode tokens
per four-year dollar with the HGX B300 = 1: the seed (light), the search's best (mid) and, where the AISim hook replayed
the family, DeepSeek-R1 on real traffic (dark). Reads results/EXP44/analysis.json (tools/exp44_analyze.py) [model, sim].
Run: python3 -B deck_figs/exp44_search.py
"""
import json

from matplotlib.patches import Patch

from style import BLUE, BLUE_L, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, RES, SURFACE, apply, plt, save

A = json.loads((RES / "EXP44" / "analysis.json").read_text())
# r37 (visual B M1, m7): each family keeps its own colour (HBM3E dark plum, HBM4 light plum, GDDR7 chiplets blue, GDDR7 on
# the chip light blue, as on mem_per_chip); the basis is the fill style: outline only = seed, hatched = search best,
# solid = DeepSeek-R1 on real traffic. The search gain is written horizontally in ink above the seed/search pair.
ROWS = [("hbm3e", "HBM3E\n(niche to\nHBM4)", HBM, HBM), ("hbm4", "HBM4", HBM_L, HBM),
        ("gddr7_fanout:>32", "chiplets\n> 32 dev.", BLUE, BLUE),
        ("gddr7_fanout:<=32", "chiplets\n≤ 32 dev.\n(no replay)", BLUE, BLUE), ("gddr7", "GDDR7\non chip", BLUE_L, BLUE)]
HOOK_FAMILY = {"hbm3e": "hbm3e", "hbm4": "hbm4", "gddr7_fanout:>32": "gddr7_fanout", "gddr7_fanout:<=32": None,
               "gddr7": "gddr7"}


def main(name="exp44_search"):
    apply()
    plt.rcParams["hatch.linewidth"] = 1.8
    fig = plt.figure(figsize=(14.0, 5.0))
    ax = fig.add_axes([0.125, 0.25, 0.865, 0.62])
    w = 0.28
    for i, (k, lab, face, edge) in enumerate(ROWS):
        t = A["test1"].get(k, {})
        hb = A.get("hook_best", {}).get(HOOK_FAMILY[k] or "", {})
        vals = [A["seeds"][k]["v57"], t.get("best_v57"), hb.get("corrected_r1")]
        for j, v in enumerate(vals):
            if not v:
                continue
            x = i + (j - 1) * w
            if j == 2:
                ax.bar(x, v, w * 0.92, color=face, edgecolor=edge, linewidth=2, zorder=3)
            else:
                ax.bar(x, v, w * 0.92, facecolor=SURFACE, edgecolor=edge, linewidth=2.2, hatch="//" if j == 1 else None,
                       zorder=3)
            if j == 1:      # search best sits beside a near-equal seed: its gain goes above the pair
                top = max(vals[0], v)
                ax.text(i - w / 2, top + 0.13, f"+{(v / vals[0] - 1) * 100:.1f} %", ha="center", va="bottom",
                        fontsize=19, color=INK, fontweight="bold")
                continue
            ax.text(x, v + 0.02, f"{v:.2f}", ha="center", va="bottom", fontsize=19, color=INK, zorder=5,
                    bbox=dict(boxstyle="square,pad=0.05", fc=SURFACE, ec="none"))
    n = len(ROWS)
    ax.bar(n, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE, linewidth=2)
    ax.text(n, 1.02, "1.00", ha="center", va="bottom", fontsize=19, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n], [r[1] for r in ROWS] + ["HGX\nB300"], fontsize=21)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=24)
    ax.set_ylim(0, 1.25)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    fig.legend(handles=[Patch(facecolor=SURFACE, edgecolor=INK2, lw=2.2, label="outline: seed (grid best)"),
                        Patch(facecolor=SURFACE, edgecolor=INK2, lw=2.2, hatch="//", label="hatched: search best (gain above)"),
                        Patch(facecolor=INK2, edgecolor=INK2, label="solid: DeepSeek-R1, real traffic")],
               loc="upper center", bbox_to_anchor=(0.5, 1.0), fontsize=19, ncol=3, frameon=False, handlelength=1.1,
               columnspacing=1.0, handletextpad=0.5)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
