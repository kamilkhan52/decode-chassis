"""Slide 'spec_search' figure (13 Dec, research; EXP69): which memory family leads once speculative decoding is in the design
objective. One quantity: decode tokens per four-year dollar with the HGX B300 = 1 (geometric mean of the four search workloads,
GPU-favourable references). Per family: the best design when Qwen3 and Llama run without drafts on both sides (evaluator v5.7),
the best design with drafts on both sides (v5.8 objective, plain grids), and, when the OpenEvolve run has finished
(results/EXP69/analysis.json), the search's best. The B300 bar is drawn beside them.
Data: results/EXP69/stage0.json "table" [model]; results/EXP69/analysis.json [model]. Run: python3 -B deck_figs/exp69_stage0.py
"""
import json

from style import BLUE, BLUE_L, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, RES, SURFACE, VIOLET, apply, plt, save

FS = 22
FAMS = (("hbm3e", "HBM3E\nper chip", HBM), ("hbm4", "HBM4\nper chip", HBM), ("gddr7_fanout", "GDDR7\nvia chiplets", BLUE),
        ("gddr7", "GDDR7\non the chip", BLUE), ("custom_dram", "custom\nmemory die", BLUE))


def main(name="exp69_stage0"):
    apply()
    t = json.loads((RES / "EXP69" / "stage0.json").read_text())["table"]
    ap = RES / "EXP69" / "analysis.json"
    srch = json.loads(ap.read_text()).get("families", {}) if ap.exists() else {}
    plt.rcParams["hatch.linewidth"] = 2.5
    fig, ax = plt.subplots(figsize=(15.5, 6.8))
    w = 0.26 if srch else 0.36
    ax.bar(0, 1.0, 0.5, color=ORANGE, edgecolor=ORANGE)
    ax.text(0, 1.03, "1.00", ha="center", va="bottom", fontsize=FS, color=INK)
    ticks, labels = [0], ["HGX B300"]
    for i, (f, lab, col) in enumerate(FAMS, start=1):
        r = t[f]
        bars = [(r["v57_best"], dict(color=SURFACE, edgecolor=col, hatch="//")), (r["v58_best"], dict(color=col, edgecolor=col))]
        if srch.get(f, {}).get("search_best"):
            bars.append((srch[f]["search_best"], dict(color=VIOLET, edgecolor=VIOLET)))
        x0 = i - w * (len(bars) - 1) / 2
        for k, (v, kw) in enumerate(bars):
            ax.bar(x0 + k * w, v, w * 0.9, linewidth=2, **kw)
            ax.text(x0 + k * w, v + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=FS - 1, color=INK)
        ticks.append(i)
        labels.append(lab)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(ticks, labels, fontsize=FS)
    ax.set_ylim(0, 1.22)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.tick_params(axis="y", labelsize=FS + 2)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=FS)
    from matplotlib.patches import Patch
    h = [Patch(facecolor=SURFACE, edgecolor=INK2, linewidth=2, hatch="//", label="best design, no drafts for Qwen3 and Llama"),
         Patch(facecolor=INK2, edgecolor=INK2, label="best design, drafts on both sides (grids)")]
    if srch:
        h.append(Patch(facecolor=VIOLET, edgecolor=VIOLET, label="search best"))
    fig.legend(handles=h, loc="upper center", fontsize=FS, ncol=len(h), frameon=False, bbox_to_anchor=(0.5, 1.0),
               labelcolor=INK, handlelength=1.6, columnspacing=1.4)
    fig.tight_layout()
    fig.subplots_adjust(top=0.88)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
