"""Slide 'long_conv' figure (12 Dec, research): Qwen3-235B on the full public Mooncake conversation trace (12,020 requests,
mean 12.4k tokens in / 342 out), AISim replays of the three designs and the HGX B300, steady ratio length-matched,
speculative decoding on both sides, EXP47's like-for-like B300 rule applied. Tokens per four-year $ with the B300 = 1.
Groups: no drafts, then draft acceptance 0.5 / 0.6 (fitted) / 0.7. Bars solid to the GPU-favourable end (B300 with R1's
uplift), hatched to the other end (Qwen same-layout uplift) [model x sim; results/EXP66/applied.json,
tools/exp66_conv_replay.py]. Run: python3 -B deck_figs/exp66_long_conv.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L, HBM), ("hbm3e", "HBM3E per chip", HBM, HBM),
        ("gddr7_fanout", "GDDR7 via chiplets", BLUE, BLUE)]
# r32: shown 1,356 px wide from a 15.5 in figure = 1.215 px per pt; 24 px needs 19.8 pt, so every text element is >= 21 pt.
FS = 21


def main(name="exp66_long_conv"):
    apply()
    a = json.loads((RES / "EXP66" / "applied.json").read_text())
    F = a["families"]
    groups = [("no drafts", {k: (F[k]["applied_nospec_applied"], None) for k, *_ in FAMS})]
    for al in ("0.5", "0.6", "0.7"):
        lab = f"drafts,\nacceptance {al}" + (" (fitted)" if al == "0.6" else "")
        groups.append((lab, {k: (F[k]["spec"][al]["bound_applied"], F[k]["spec"][al]["primary_applied"]) for k, *_ in FAMS}))
    fig, ax = plt.subplots(figsize=(15.5, 6.4))
    w = 0.2
    for gi, (lab, vals) in enumerate(groups):
        for j, (k, _, col, edge) in enumerate(FAMS):
            lo, hi = vals[k]
            x = gi + (j - 1.5) * w
            ax.bar(x, lo, w * 0.92, color=col, edgecolor=edge, linewidth=2)
            if hi:
                ax.bar(x, hi - lo, w * 0.92, bottom=lo, color="white", edgecolor=edge, linewidth=2, hatch="//")
            txt = f"{lo:.2f}–{hi:.2f}" if hi else f"{lo:.2f}"
            ax.text(x, (hi or lo) + 0.05, txt, ha="center", va="bottom", fontsize=FS, color=INK, rotation=90)
        ax.bar(gi + 1.5 * w, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(range(len(groups)), [g[0] for g in groups], fontsize=FS)
    ax.set_ylim(0, 2.45)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    from matplotlib.patches import Patch
    h = [Patch(facecolor=c, edgecolor=e, linewidth=2, label=l) for _, l, c, e in FAMS] + \
        [Patch(facecolor=ORANGE, edgecolor=ORANGE, label="HGX B300"),
         Patch(facecolor="white", edgecolor=INK, hatch="//", label="range to the lower B300 uplift")]
    fig.legend(handles=h, loc="upper center", fontsize=FS, ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.text(0.08, 0.01, "Qwen3-235B, Mooncake conversation trace (12,020 requests, 12.4k in), 35 tok/s per user, margin 0.5",
             fontsize=FS, color=INK)
    fig.tight_layout()
    fig.subplots_adjust(top=0.78, bottom=0.2)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
