"""Slide 'speed_context' figure (12 Dec): how the HBM designs' lead over the HGX B300 moves with per-user speed and context.
Left: Qwen3-235B coding window (5.8k in / 0.8k out), tokens per four-year $ with the B300 = 1, at 35 / 50 / 75 output
tokens/s per user; 35: EXP47 applied; 50 and 75: EXP50 amendment C, against the strongest B300 variant [model × sim].
Right: Qwen3-235B steady ratio at 2k / 8k / 32k / 128k tokens in, 1k out, 35 tok/s [model]. B300 bar = 1 drawn in each group.
Data: results/PHASE7/speed_context.json (tools/phase7_speed_context.py). Run: python3 -B deck_figs/phase7_speed_context.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L, HBM), ("hbm3e", "HBM3E per chip", HBM, HBM),
        ("gddr7_fanout", "GDDR7 via chiplets", BLUE, BLUE)]
# r32: shown 1,400 px wide from a 17 in figure = 1.144 px per pt; 24 px needs 21.0 pt, so every text element is >= 22 pt.
FS = 22


def panel(ax, groups, title, held=(), whisk=None):
    w = 0.2
    for gi, (lab, vals) in enumerate(groups):
        for j, (k, _, col, edge) in enumerate(FAMS):
            v = vals.get(k)
            x = gi + (j - 1.5) * w
            if v and whisk and (gi, k) in whisk:      # range over the shared fixed per-layer time x0.8 / x1.2 (EXP50 D)
                lo, hi = whisk[(gi, k)]
                ax.plot([x, x], [lo, hi], color=INK, lw=2.5, zorder=5)
                ax.plot([x - w * 0.2, x + w * 0.2], [lo, lo], color=INK, lw=2.5, zorder=5)
                ax.plot([x - w * 0.2, x + w * 0.2], [hi, hi], color=INK, lw=2.5, zorder=5)
            if v:
                if (gi, k) in held:      # white hatching shows on every fill; outline redrawn in the design colour
                    ax.bar(x, v, w * 0.92, color=col, edgecolor="white", linewidth=0, hatch="//")
                    ax.bar(x, v, w * 0.92, fill=False, edgecolor=edge, linewidth=2)
                else:
                    ax.bar(x, v, w * 0.92, color=col, edgecolor=edge, linewidth=2)
                top = max(v, (whisk or {}).get((gi, k), (0, 0))[1])
                ax.text(x, top + 0.10, f"{v:.2f}", ha="center", va="bottom", fontsize=FS, color=INK, rotation=90)
        ax.bar(gi + 1.5 * w, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(range(len(groups)), [g[0] for g in groups], fontsize=FS)
    ax.set_title(title, fontsize=FS, color=INK, loc="left")
    ax.set_ylim(0, 2.45)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])


def main(name="phase7_speed_context"):
    apply()
    r = json.loads((RES / "PHASE7" / "speed_context.json").read_text())
    # EXP50 after the fresh review (amendment C): 50 and 75 tok/s against the strongest B300 variant at that speed
    # (results/EXP50/applied_review.json); 35 tok/s: the published EXP47 values (Decisions 12 Dec 01:22).
    ar = json.loads((RES / "EXP50" / "applied_review.json").read_text())
    e47 = json.loads((RES / "EXP47" / "applied.json").read_text())["families"]
    speed, held = [("35 tok/s\nper user", {k: e47[k]["blcoder"]["applied"] for k, *_ in FAMS})], set()
    for u in (50, 75):
        speed.append((f"{u} tok/s\nper user", {k: ar[k]["blcoder"][f"u{u}"]["applied"] for k, *_ in FAMS}))
    ft = json.loads((RES / "EXP50" / "fixed_time.json").read_text())
    whisk = {}
    for gi, u in enumerate((35, 50, 75)):
        for k in ("hbm4", "hbm3e"):
            vals = [ft[kk][k]["blcoder"][f"u{u}"]["applied"] for kk in ("k0.8", "k1.0", "k1.2")]
            whisk[(gi, k)] = (min(vals), max(vals))
    ctx = [(f"{c}k in", {k: r[k]["qwen3"][f"ctx{c}k|u35"]["steady"] for k, *_ in FAMS}) for c in (2, 8, 32, 128)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(17.0, 6.4), sharey=True)
    panel(a, speed, "Qwen3 coding (5.8k in), by speed; no speculation", held, whisk)
    fig.text(0.07, 0.01, "whiskers: shared fixed per-layer time of both machines ×0.8 to ×1.2", fontsize=FS, color=INK)
    if held:
        fig.text(0.07, 0.01, "hatched: replay at this speed not steady (under half the run); bar uses the 35 tok/s traffic adjustment", fontsize=FS, color=INK)
    panel(b, ctx, "Qwen3 steady, 35 tok/s, by context; no speculation")
    a.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    from matplotlib.patches import Patch
    h = [Patch(facecolor=c, edgecolor=e, linewidth=2, label=l) for _, l, c, e in FAMS] + \
        [Patch(facecolor=ORANGE, edgecolor=ORANGE, label="HGX B300")]
    fig.legend(handles=h, loc="upper center", fontsize=FS, ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    fig.subplots_adjust(top=0.78, bottom=fig.subplotpars.bottom + 0.025)   # r32: clear the caption below the ticks
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
