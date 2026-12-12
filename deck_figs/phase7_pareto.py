"""Phase 7 figure: the model frontier on evaluator v5.7 (results/PHASE7/pareto_v57.json, overall.models): the designs no other
design beats on both DeepSeek-R1 and Qwen3-235B (steady model, 35 tok/s per user, 8k / 1k, margin 0.5), as paired bars of
tokens per four-year $ with the HGX B300 = 1 (B300 bar drawn). Ordered by compute per byte. [model]
Run: python3 -B deck_figs/phase7_pareto.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save


def main(name="phase7_pareto"):
    apply()
    pts = json.loads((RES / "PHASE7" / "pareto_v57.json").read_text())["overall"]["models"]
    pts = sorted(pts, key=lambda p: -p["raw"]["flop_per_byte"])
    fig, ax = plt.subplots(figsize=(15.0, 5.2))
    w = 0.36
    for i, p in enumerate(pts):
        d = p["raw"]
        for j, (v, col, hat) in enumerate([(p["r1"], "white", "//"), (p["qwen3"], HBM, None)]):   # r27: model by hatch
            x = i + (j - 0.5) * w
            ax.bar(x, v, w * 0.92, color=col, edgecolor=HBM, linewidth=2, hatch=hat)
            ax.text(x, v + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=20, color=INK)
    n = len(pts)
    ax.bar(n, 1.0, 0.5, color=ORANGE, edgecolor=ORANGE)
    ax.text(n, 1.03, "1.00", ha="center", va="bottom", fontsize=20, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    labs = [f"{p['raw']['memory'].upper()}\n{p['raw']['units_per_chip']} stacks,\n{p['raw']['flop_per_byte']:.0f} FLOP/B" for p in pts]
    ax.set_xticks(list(range(n)) + [n], labs + ["HGX\nB300"], fontsize=19)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 1.85)
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor="white", edgecolor=HBM, hatch="//", linewidth=2, label="DeepSeek-R1"),
                       Patch(facecolor=HBM, edgecolor=HBM, linewidth=2, label="Qwen3-235B")],
              loc="upper left", fontsize=20, ncol=2, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
