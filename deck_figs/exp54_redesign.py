"""EXP54 part A figure (12 Dec): the best known design at each compute-per-byte value, re-scored with speculative decoding on
both sides (alpha 0.6) on Qwen3-235B traffic, tokens per four-year $ with the HGX B300 = 1, the lower of the chat and coding
windows (proxy: steady x the family seed's measured traffic adjustment) [model x sim proxy]; each bar is a range, solid to the
B300-with-R1's-uplift end, pale top to the B300 x 1.33 end; the two AISim-replayed part B designs have a bold outline
(results/EXP54/partA_summary.json, best_by_flop_per_byte). Run: python3 -B deck_figs/exp54_redesign.py
"""
import json

from style import HBM, HBM_L, INK, LIGHT, ORANGE, RES, SURFACE, apply, plt, save


def main(name="exp54_redesign"):
    apply()
    s = json.loads((RES / "EXP54" / "partA_summary.json").read_text())["best_by_flop_per_byte"]
    # 12 Dec 03:13 (EXP57, Fable-reviewed): the part A proxies are against the B300 with R1's uplift; x 1.546 / 1.3256
    # (results/EXP57/applied.json multiplier) gives the B300 x 1.33 reading.
    # r31 (reader N3, visual minor b): drawn as on the other slides, neither end preferred: each bar solid from 0 to the
    # R1-uplift end, pale top with a dashed outline up to the x 1.33 end; replayed designs get a bold dark outline (hatching
    # means "range" elsewhere in the deck). Labels: R1-uplift end inside the bar base, x 1.33 end above the bar; text >= 22 pt.
    M = json.loads((RES / "EXP57" / "applied.json").read_text())["multiplier"]
    fbs = sorted({float(k.split("|")[1]) for k in s if k.split("|")[0] in ("hbm4", "hbm3e")})
    fig, ax = plt.subplots(figsize=(16.0, 5.6))
    w = 0.38

    def rng(x, lo, hi, col, bw, replayed=False):
        ax.bar(x, lo, bw, color=col, edgecolor=HBM, linewidth=2, zorder=2)
        ax.bar(x, hi - lo, bw, bottom=lo, facecolor=SURFACE, edgecolor=HBM, linewidth=2, linestyle=(0, (3, 1.5)), zorder=2)
        if replayed:
            ax.bar(x, hi, bw, fill=False, edgecolor=INK, linewidth=5, zorder=3)
        ax.text(x, 0.03, f"{lo:.2f}", ha="center", va="bottom", fontsize=22, color=INK if col == HBM_L else "white",
                rotation=90, zorder=5)
        ax.text(x, hi + 0.045, f"{hi:.2f}", ha="center", va="bottom", fontsize=22, color=INK, rotation=90, zorder=5,
                bbox=dict(boxstyle="square,pad=0.04", fc=SURFACE, ec="none"))   # hides the 1.0 line behind the label

    for j, (fam, col) in enumerate((("hbm4", HBM_L), ("hbm3e", HBM))):
        for i, fb in enumerate(fbs):
            v = s.get(f"{fam}|{fb}")
            x = i + (j - 0.5) * w
            if not v:
                ax.text(x, 0.03, "none", ha="center", va="bottom", fontsize=22, color=INK, rotation=90)
                continue
            lo = min(v["proxy_chat"], v["proxy_coding"])     # B300 with R1's uplift
            rng(x, lo, lo * M, col, w * 0.92)                 # up to the B300 x 1.33
    n = len(fbs)
    # Part B (12 Dec 03:27): the two best qualifiers replayed in AISim (own traffic factor; results/EXP54/partB.json),
    # lower of the two windows at each end: applied_r1_bound (solid) to applied_primary (x 1.33, pale top).
    pb = json.loads((RES / "EXP54" / "partB.json").read_text())
    reps = [("q1_hbm4_9x6_175_torus", "9×6\n175"), ("q2_hbm4_6x6_200_l8", "6×6\n200")]
    for i, (k, lab) in enumerate(reps):
        a = pb[k]["applied"]
        hi = min(a[t]["applied_primary"] for t in a)
        lo = min(a[t]["applied_r1_bound"] for t in a)
        rng(n + 0.3 + i * 0.75, lo, hi, HBM_L, 0.55, replayed=True)
    ax.annotate("replayed", xy=(n + 0.675, 0), xycoords=("data", "axes fraction"), xytext=(0, -66),
                textcoords="offset points", ha="center", va="top", fontsize=22, color=INK, weight="bold")
    xb = n + 1.95
    ax.bar(xb, 1.0, 0.5, color=ORANGE)
    ax.text(xb, 1.03, "1.00", ha="center", va="bottom", fontsize=22, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n + 0.3, n + 1.05, xb], [f"{int(f)}" for f in fbs] + [r[1] for r in reps] + ["HGX\nB300"], fontsize=22)
    ax.set_xlabel("chip compute per byte of memory bandwidth (FLOP/byte)", fontsize=22)
    ax.set_ylabel("tokens per four-year $,\nB300 = 1 (lower of\nchat and coding)", fontsize=22)
    ax.set_ylim(0, 1.5)
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    from matplotlib.patches import Patch
    h = [Patch(facecolor=HBM_L, edgecolor=HBM, linewidth=2), Patch(facecolor=HBM, edgecolor=HBM, linewidth=2),
         Patch(fill=False, edgecolor=INK, linewidth=4.5),
         Patch(facecolor=SURFACE, edgecolor=HBM, linewidth=2, linestyle=(0, (3, 1.5)))]
    l = ["HBM4 per chip", "HBM3E per chip", "bold outline: replayed in AISim",
         "solid: B300 with R1's uplift; pale top: up to a B300 × 1.33 (neither end preferred)"]
    leg = ax.legend(h[:3], l[:3], loc="lower left", bbox_to_anchor=(-0.02, 1.13), fontsize=22, frameon=False, ncol=3,
                    labelcolor=INK, handlelength=1.5, handletextpad=0.5, columnspacing=1.5)
    ax.add_artist(leg)
    leg.set_in_layout(False)
    leg2 = ax.legend(h[3:], l[3:], loc="lower left", bbox_to_anchor=(-0.02, 1.0), fontsize=22, frameon=False,
              labelcolor=INK, handlelength=1.5, handletextpad=0.5)
    leg2.set_in_layout(False)
    fig.tight_layout()
    fig.subplots_adjust(top=0.78)   # room for the two legend rows above the axes
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
