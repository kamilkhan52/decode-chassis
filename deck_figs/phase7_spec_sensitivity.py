"""Slide 'spec_sensitivity' figure (12 Dec, research): memory price and context with speculative decoding on both sides.
Left: Qwen3-235B coding traffic (5.8k in), tokens per four-year $ with the HGX B300 = 1, at every memory $/GB x 0.5 / 1 / 1.5 / 2
(chassis cost only; B300 held; HBM4's x1 is the 2027 press-reported price, x0.5 its 2H26 price) [model x sim; results/PHASE7/spec_price.json, tools/phase7_spec_price.py].
Right: Qwen3-235B steady model at 2k / 8k / 32k / 128k tokens in, 1k out, 35 tok/s per user, acceptance 0.6
[model; results/PHASE7/spec_context.json, tools/phase7_spec_context.py].
Each bar: solid to the GPU-favourable end (B300 credited with DeepSeek-R1's measured uplift), hatched up to the other end
(Qwen-family same-layout uplift); neither end preferred (EXP60). B300 bar = 1 in every group.
Run: python3 -B deck_figs/phase7_spec_sensitivity.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L, HBM), ("hbm3e", "HBM3E per chip", HBM, HBM),
        ("gddr7_fanout", "GDDR7 via chiplets", BLUE, BLUE)]


def panel(ax, groups, title):
    w = 0.2
    for gi, (lab, vals) in enumerate(groups):
        for j, (k, _, col, edge) in enumerate(FAMS):
            lo, hi = vals[k]
            x = gi + (j - 1.5) * w
            ax.bar(x, lo, w * 0.92, color=col, edgecolor=edge, linewidth=2)
            ax.bar(x, hi - lo, w * 0.92, bottom=lo, color="white", edgecolor=edge, linewidth=2, hatch="//")
            ax.text(x, hi + 0.06, f"{lo:.2f}–{hi:.2f}", ha="center", va="bottom", fontsize=22, color=INK, rotation=90)
        ax.bar(gi + 1.5 * w, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(range(len(groups)), [g[0] for g in groups], fontsize=22)
    ax.set_title(title, fontsize=24, color=INK, loc="left")
    ax.set_ylim(0, 2.3)   # r31: room for the 22 pt rotated range labels above the tallest bar
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])


def main(name="phase7_spec_sensitivity"):
    apply()
    p = json.loads((RES / "PHASE7" / "spec_price.json").read_text())["families"]
    c = json.loads((RES / "PHASE7" / "spec_context.json").read_text())["qwen3"]
    price = []
    for x in ("0.5", "1.0", "1.5", "2.0"):
        w = {k: (p[k]["workloads"]["qwen3_coding"]["at_price_lo"][x], p[k]["workloads"]["qwen3_coding"]["at_price_hi"][x])
             for k, *_ in FAMS}
        price.append((f"memory\n×{float(x):g}" if x != "1.0" else "evaluator\nprices", w))
    ctx = [(f"{n}k in", {k: (c[f"{k}|a0.6|ctx{n}k"]["bound_spec"], c[f"{k}|a0.6|ctx{n}k"]["primary_spec"]) for k, *_ in FAMS})
           for n in (2, 8, 32, 128)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(17.0, 6.9), sharey=True)
    panel(a, price, "Qwen3 coding traffic, by memory $/GB")
    panel(b, ctx, "Qwen3 steady, 35 tok/s, by context")
    a.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    from matplotlib.patches import Patch
    h = [Patch(facecolor=c_, edgecolor=e, linewidth=2, label=l) for _, l, c_, e in FAMS] + \
        [Patch(facecolor=ORANGE, edgecolor=ORANGE, label="HGX B300"),
         Patch(facecolor="white", edgecolor=INK, hatch="//", label="solid: B300 with R1's uplift; hatched: to × 1.33")]
    fig.legend(handles=h, loc="upper center", fontsize=22, ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.5, handletextpad=0.5, columnspacing=1.2)   # r31: every text >= 22 pt (shown 1,480 px wide)
    fig.text(0.07, 0.01, "drafts on both sides · margin 0.5 · B300 price held · HBM4 at ×1 = its 2027 forecast, ×0.5 = its 2H26 price",
             fontsize=22, color=INK)
    fig.tight_layout()
    fig.subplots_adjust(top=0.76, bottom=0.17)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
