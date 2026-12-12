"""EXP45 figure: the EXP44 seeds on real traffic for two models, tokens per four-year $ with the HGX B300 = 1:
DeepSeek-R1 (light; results/PHASE7/rack_carryover.json, from the EXP44 hook) and Qwen3-235B (mid: results/EXP45/<family>.json, arm A, Mooncake;
dark: armB_<family>.json, 8k Bailian windows; qualified traces only). A family without a qualifying Qwen3 trace gets a "not qualified" label. [sim, AISim]
Run: python3 -B deck_figs/exp45_qwen.py
"""
import json

from style import HBM, BLUE, INK, INK2, LIGHT, MUTED, ORANGE, RES, apply, plt, save

R1 = json.loads((RES / "PHASE7" / "rack_carryover.json").read_text())["designs"]
ROWS = [("hbm3e", "HBM3E\nper chip", HBM), ("hbm4", "HBM4\nper chip", HBM), ("gddr7_fanout", "GDDR7 via\nchiplets", BLUE)]


def main(name="exp45_qwen"):
    apply()
    fig, ax = plt.subplots(figsize=(14.0, 5.0))
    w = 0.27
    for i, (k, lab, col) in enumerate(ROWS):
        q = json.loads((RES / "EXP45" / f"{k}.json").read_text())
        pb = RES / "EXP45" / f"armB_{k}.json"
        qb = json.loads(pb.read_text()) if pb.exists() else {}
        if not q.get("corrected_qwen3") and pb.exists() and not qb.get("corrected_qwen3"):
            ax.text(i + w / 2, 0.06, "not steady\n(both windows)", ha="center", va="bottom", fontsize=19, color=INK2)
        for j, (v, alpha, have) in enumerate([(R1[k]["over_b300_r1_traffic"], 0.3, True),
                                              (q.get("corrected_qwen3"), 0.65, True),
                                              (qb.get("corrected_qwen3"), 1.0, pb.exists())]):
            x = i + (j - 1) * w
            if v:
                ax.bar(x, v, w * 0.92, color=col, alpha=alpha, edgecolor=col, linewidth=2)
                ax.text(x, v + 0.025, f"{v:.2f}", ha="center", va="bottom", fontsize=20, color=INK)
            elif not have:
                ax.text(x, 0.05, "pending", ha="center", va="bottom", fontsize=19, color=INK2)
    n = len(ROWS)
    ax.bar(n, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE)
    ax.text(n, 1.025, "1.00", ha="center", va="bottom", fontsize=20, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n], [r[1] for r in ROWS] + ["HGX B300\n(Qwen3: sim.)"], fontsize=20)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 1.5)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor="#777", alpha=0.3, label="DeepSeek-R1 traffic"),
                       Patch(facecolor="#777", alpha=0.65, label="Qwen3, 2k-request windows"),
                       Patch(facecolor="#777", alpha=1.0, label="Qwen3, 8k-request windows")],
              loc="upper center", bbox_to_anchor=(0.47, 1.02), fontsize=20, ncol=1, frameon=False, handlelength=1.2)
    save(fig, name)


if __name__ == "__main__":
    main()
