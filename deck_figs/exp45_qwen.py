"""EXP45 figure: the EXP44 seeds on real traffic for two models, tokens per four-year $ with the HGX B300 = 1:
DeepSeek-R1 (light; results/PHASE7/rack_carryover.json, from the EXP44 hook) and Qwen3-235B (dark; results/EXP45/<family>.json,
arm A, qualified traces only). A family without a qualifying Qwen3 trace gets a "not qualified" label. [sim, AISim]
Run: python3 -B deck_figs/exp45_qwen.py
"""
import json

from style import AMBER, BLUE, INK, LIGHT, MUTED, ORANGE, RES, apply, plt, save

R1 = json.loads((RES / "PHASE7" / "rack_carryover.json").read_text())["designs"]
ROWS = [("hbm3e", "HBM3E\nper chip", AMBER), ("hbm4", "HBM4\nper chip", AMBER), ("gddr7_fanout", "GDDR7 via\nchiplets", BLUE)]


def main(name="exp45_qwen"):
    apply()
    fig, ax = plt.subplots(figsize=(14.0, 5.0))
    w = 0.36
    for i, (k, lab, col) in enumerate(ROWS):
        q = json.loads((RES / "EXP45" / f"{k}.json").read_text())
        for j, (v, alpha) in enumerate([(R1[k]["over_b300_r1_traffic"], 0.35), (q.get("corrected_qwen3"), 1.0)]):
            x = i + (j - 0.5) * w
            if v:
                ax.bar(x, v, w * 0.92, color=col, alpha=alpha, edgecolor=col, linewidth=2)
                ax.text(x, v + 0.025, f"{v:.2f}", ha="center", va="bottom", fontsize=18, color=INK)
            else:
                ax.text(x, 0.05, "not\nqualified", ha="center", va="bottom", fontsize=15, color=MUTED)
    n = len(ROWS)
    ax.bar(n, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE)
    ax.text(n, 1.025, "1.00", ha="center", va="bottom", fontsize=18, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n], [r[1] for r in ROWS] + ["HGX\nB300"], fontsize=19)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 1.45)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor="#777", alpha=0.35, label="DeepSeek-R1, real traffic"),
                       Patch(facecolor="#777", alpha=1.0, label="Qwen3-235B, real traffic")],
              loc="upper right", fontsize=18, ncol=2, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
