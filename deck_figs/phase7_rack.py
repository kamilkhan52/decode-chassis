"""Phase 7 synthesis figure: the four chassis designs of the corrected evaluator on real DeepSeek-R1 traffic against both GPU
baselines. Left: decode tokens per four-year $ with the HGX B300 = 1 (B300 bar shown). Right: the same with a GB300 NVL72
rack = 1 at its mid price; thin marks show the low and high rack price. Reads results/PHASE7/rack_carryover.json
(tools/phase7_rack.py) [model, sim, measured].
Run: python3 -B deck_figs/phase7_rack.py
"""
import json

from style import HBM, HBM_L, BLUE, INK, LIGHT, ORANGE, RES, apply, plt, save

A = json.loads((RES / "PHASE7" / "rack_carryover.json").read_text())
ORDER = [("hbm3e", "HBM3E", HBM), ("hbm4", "HBM4", HBM_L),
         ("gddr7_fanout", "GDDR7\nchiplets", BLUE), ("gddr7", "GDDR7\non chip", BLUE)]


def panel(ax, key, ref_label, title):
    rows = [(lab, A["designs"][k], col) for k, lab, col in ORDER if k in A["designs"]]
    for i, (lab, d, col) in enumerate(rows):
        v = d["over_b300_r1_traffic"] if key is None else d["over_nvl72"]["mid"]
        ax.bar(i, v, 0.62, color=col, edgecolor=HBM if col == HBM_L else col, linewidth=2.5 if col == HBM_L else 0)
        top = v if key is None else max(v, d["over_nvl72"]["high"])
        ax.text(i, top + 0.025, f"{v:.2f}", ha="center", va="bottom", fontsize=20, color=INK)
        if key is not None:
            lo, hi = d["over_nvl72"]["low"], d["over_nvl72"]["high"]
            ax.plot([i - 0.18, i + 0.18], [hi, hi], color=INK, lw=1.5)
            ax.plot([i - 0.18, i + 0.18], [lo, lo], color=INK, lw=1.5)
            ax.plot([i, i], [lo, hi], color=INK, lw=1.0)
    n = len(rows)
    ax.bar(n, 1.0, 0.62, color=ORANGE, edgecolor=ORANGE)
    ax.text(n, 1.025, "1.00", ha="center", va="bottom", fontsize=20, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n + 1)), [r[0] for r in rows] + [ref_label], fontsize=20)
    ax.set_ylim(0, 1.25)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_title(title, fontsize=21, loc="left")


def main(name="phase7_rack"):
    apply()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14.0, 5.0), sharey=True)
    panel(a1, None, "B300", "against the 8-GPU server")
    panel(a2, "nvl72", "NVL72", "against the 72-GPU rack (whiskers: rack price)")
    a1.set_ylabel("tokens per four-year $\n(GPU system = 1)", fontsize=22)
    save(fig, name)


if __name__ == "__main__":
    main()
