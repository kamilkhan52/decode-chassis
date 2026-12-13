"""EXP54 part A figure (12 Dec): the best known design at each compute-per-byte value, re-scored with speculative decoding on
both sides (alpha 0.6) on Qwen3-235B traffic, tokens per four-year $ with the HGX B300 = 1, the lower of the chat and coding
windows (proxy: steady x the family seed's measured traffic adjustment) [model x sim proxy]
(results/EXP54/partA_summary.json, best_by_flop_per_byte). Run: python3 -B deck_figs/exp54_redesign.py
"""
import json

from style import HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save


def main(name="exp54_redesign"):
    apply()
    s = json.loads((RES / "EXP54" / "partA_summary.json").read_text())["best_by_flop_per_byte"]
    # 12 Dec 03:13 (EXP57, Fable-reviewed): bars = primary Qwen3 reference (Qwen family's same-layout factor 1.33), i.e. the
    # part A proxies x 1.546 / 1.3256 (results/EXP57/applied.json multiplier); dark ticks = with R1's factor (GPU-favourable).
    # r30 (EXP60 ruling, neither end preferred): the R1-uplift end is drawn as orange dashed ticks, as on qwen_hbm.
    M = json.loads((RES / "EXP57" / "applied.json").read_text())["multiplier"]
    fbs = sorted({float(k.split("|")[1]) for k in s if k.split("|")[0] in ("hbm4", "hbm3e")})
    fig, ax = plt.subplots(figsize=(16.0, 5.4))
    w = 0.38
    for j, (fam, lab, col) in enumerate((("hbm4", "HBM4 per chip", HBM_L), ("hbm3e", "HBM3E per chip", HBM))):
        for i, fb in enumerate(fbs):
            v = s.get(f"{fam}|{fb}")
            if not v:
                ax.text(i + (j - 0.5) * w, 0.03, "none", ha="center", va="bottom", fontsize=19, color=INK, rotation=90)
                continue
            yb = min(v["proxy_chat"], v["proxy_coding"])
            y = yb * M
            x = i + (j - 0.5) * w
            ax.plot([x - w * 0.42, x + w * 0.42], [yb, yb], color=ORANGE, lw=4.5, ls=(0, (2, 1)), dash_capstyle="butt", zorder=4)
            ax.bar(x, y, w * 0.92, color=col, edgecolor=HBM, linewidth=2, label=lab if i == 0 or (fam == "hbm3e" and fb == 150) else None)
            # r30: value inside the bar at its base, clear of the 1.0 line
            ax.text(x, 0.03, f"{y:.2f}", ha="center", va="bottom", fontsize=19, color=INK if col == HBM_L else "white",
                    rotation=90, zorder=5)
    n = len(fbs)
    # Part B (12 Dec 03:27): the two best qualifiers replayed in AISim (own traffic factor; results/EXP54/partB.json),
    # lower of the two windows, primary reference; tick = R1-factor bound.
    pb = json.loads((RES / "EXP54" / "partB.json").read_text())
    reps = [("q1_hbm4_9x6_175_torus", "9×6\n175"), ("q2_hbm4_6x6_200_l8", "6×6\n200")]
    for i, (k, lab) in enumerate(reps):
        a = pb[k]["applied"]
        y = min(a[t]["applied_primary"] for t in a)
        yb = min(a[t]["applied_r1_bound"] for t in a)
        x = n + 0.3 + i * 0.75
        ax.bar(x, y, 0.55, color=HBM_L, edgecolor=HBM, linewidth=2, hatch="//")
        ax.plot([x - 0.25, x + 0.25], [yb, yb], color=ORANGE, lw=4.5, ls=(0, (2, 1)), dash_capstyle="butt", zorder=4)
        ax.text(x, 0.03, f"{y:.2f}", ha="center", va="bottom", fontsize=19, color=INK, rotation=90, zorder=5,
                bbox=dict(boxstyle="square,pad=0.1", fc=HBM_L, ec="none"))
    ax.text(n + 0.675, -0.33, "replayed", ha="center", va="top", fontsize=19, color=INK)
    xb = n + 1.95
    ax.bar(xb, 1.0, 0.5, color=ORANGE)
    ax.text(xb, 1.03, "1.00", ha="center", va="bottom", fontsize=19, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n + 0.3, n + 1.05, xb], [f"{int(f)}" for f in fbs] + [r[1] for r in reps] + ["HGX\nB300"], fontsize=19)
    ax.set_xlabel("chip compute per byte of memory bandwidth (FLOP/byte)", fontsize=21)
    ax.set_ylabel("tokens per four-year $,\nB300 = 1 (lower of\nchat and coding)", fontsize=21)
    ax.set_ylim(0, 1.62)
    from matplotlib.lines import Line2D
    h, l = ax.get_legend_handles_labels()
    h.append(Line2D([0], [0], color=ORANGE, lw=4.5, ls=(0, (2, 1))))
    l.append("B300 with R1's uplift (other end of the range)")
    ax.legend(h, l, loc="upper right", fontsize=19, frameon=False, ncol=3, labelcolor=INK)
    save(fig, name)


if __name__ == "__main__":
    main()
