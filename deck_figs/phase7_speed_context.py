"""Slide 'speed_context' figure (12 Dec): how the HBM designs' lead over the HGX B300 moves with per-user speed and context.
Left: Qwen3-235B coding window (5.8k in / 0.8k out), tokens per four-year $ with the B300 = 1, at 20 / 35 / 50 / 75 output
tokens/s per user; steady ratio at the window's lengths × the traffic adjustment measured at that speed (EXP50; 35 tok/s: EXP47) [model × sim].
Right: Qwen3-235B steady ratio at 2k / 8k / 32k / 128k tokens in, 1k out, 35 tok/s [model]. B300 bar = 1 drawn in each group.
Data: results/PHASE7/speed_context.json (tools/phase7_speed_context.py). Run: python3 -B deck_figs/phase7_speed_context.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L, HBM), ("hbm3e", "HBM3E per chip", HBM, HBM),
        ("gddr7_fanout", "GDDR7 via chiplets", BLUE, BLUE)]


def panel(ax, groups, title, held=()):
    w = 0.2
    for gi, (lab, vals) in enumerate(groups):
        for j, (k, _, col, edge) in enumerate(FAMS):
            v = vals.get(k)
            x = gi + (j - 1.5) * w
            if v:
                if (gi, k) in held:      # white hatching shows on every fill; outline redrawn in the design colour
                    ax.bar(x, v, w * 0.92, color=col, edgecolor="white", linewidth=0, hatch="//")
                    ax.bar(x, v, w * 0.92, fill=False, edgecolor=edge, linewidth=2)
                else:
                    ax.bar(x, v, w * 0.92, color=col, edgecolor=edge, linewidth=2)
                ax.text(x, v + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=18, color=INK, rotation=90)
        ax.bar(gi + 1.5 * w, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(range(len(groups)), [g[0] for g in groups], fontsize=20)
    ax.set_title(title, fontsize=22, color=INK, loc="left")
    ax.set_ylim(0, 2.35)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])


def main(name="phase7_speed_context"):
    apply()
    r = json.loads((RES / "PHASE7" / "speed_context.json").read_text())
    speed, held = [], set()
    for u in (20, 35, 50, 75):
        v = {k: r[k]["qwen3"][f"blcoder|u{u}"]["traffic"] for k, *_ in FAMS}
        m = RES / "EXP50" / f"u{u}.json"          # EXP50: adjustment measured at this speed (35: EXP47, already measured)
        fam = json.loads(m.read_text()).get("families", {}) if m.exists() else {}
        for k in v:
            row = (fam.get(k) or {}).get("blcoder") or {}
            if row.get("qualified") and row.get("applied"):
                v[k] = row["applied"]
            elif u != 35:
                held.add((len(speed), k))
        speed.append((f"{u} tok/s\nper user", v))
    ctx = [(f"{c}k in", {k: r[k]["qwen3"][f"ctx{c}k|u35"]["steady"] for k, *_ in FAMS}) for c in (2, 8, 32, 128)]
    fig, (a, b) = plt.subplots(1, 2, figsize=(17.0, 6.4), sharey=True)
    panel(a, speed, "Qwen3 coding traffic (5.8k in), by per-user speed", held)
    if held:
        fig.text(0.07, 0.01, "hatched: replay at this speed not steady (under half the run); bar uses the 35 tok/s traffic adjustment", fontsize=18, color=INK)
    panel(b, ctx, "Qwen3 steady model at 35 tok/s, by context")
    a.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    from matplotlib.patches import Patch
    h = [Patch(facecolor=c, edgecolor=e, linewidth=2, label=l) for _, l, c, e in FAMS] + \
        [Patch(facecolor=ORANGE, edgecolor=ORANGE, label="HGX B300")]
    fig.legend(handles=h, loc="upper center", fontsize=19, ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout()
    fig.subplots_adjust(top=0.78)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
