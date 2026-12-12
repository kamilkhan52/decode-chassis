"""EXP63 figure (12 Dec): Llama-3.1-70B, speculative decoding on both sides (alpha 0.708), tokens per four-year $ with the
HGX B300 = 1, at 35 and 50 tok/s per user, three per-chip families. Tall light bar: against the Llama-calibrated B300 (EXP52
central); dark inner bar: against the GPU-favourable bound (R1's measured / model factor borrowed). Whiskers: alpha 0.6-0.8.
Data results/EXP63/llama50_spec.json (tools/exp63_llama50_spec.py).
Run: python3 -B deck_figs/exp63_llama_speed.py
"""
import json

from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from style import HBM, HBM_L, INK, LIGHT, MUTED, ORANGE, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip"), ("hbm3e", "HBM3E per chip"), ("gddr7_fanout", "GDDR7 via chiplets")]
TRS = [("bltraceA", "chat"), ("blcoder", "coding")]


def main(name="exp63_llama_speed"):
    apply()
    c = json.loads((RES / "EXP63" / "llama50_spec.json").read_text())["cells"]
    fig, ax = plt.subplots(figsize=(16.0, 5.4))
    w, x0, ticks, labs = 0.36, 0.0, [], []
    for fi, (f, fl) in enumerate(FAMS):
        for ui, u in enumerate((35, 50)):
            xc = fi * 2.6 + ui * 1.05
            ticks.append(xc); labs.append(f"{u} tok/s\nper user")
            for ti, (tr, tl) in enumerate(TRS):
                x = xc + (ti - 0.5) * w
                m = c[f"{f}|{tr}|u{u}|a0.708"]
                lo = [c[f"{f}|{tr}|u{u}|a{a}"] for a in (0.6, 0.8)]
                hat = "//" if tr == "blcoder" else None
                ax.bar(x, m["central_spec"], w * 0.92, color=HBM_L, edgecolor=HBM, lw=1.5, hatch=hat, zorder=2)
                ax.bar(x, m["bound_spec"], w * 0.6, color=HBM, edgecolor="white", lw=1, zorder=3)
                cs = [v["central_spec"] for v in lo]; bs = [v["bound_spec"] for v in lo]
                ax.plot([x, x], [min(cs), max(cs)], color=INK, lw=1.5, zorder=4)
                ax.text(x, max(cs) + 0.03, f"{m['central_spec']:.2f}", ha="center", va="bottom", fontsize=15,
                        color=INK)
                ax.text(x, m["bound_spec"] / 2, f"{m['bound_spec']:.2f}", ha="center", va="center", fontsize=12,
                        color="white", rotation=0, zorder=5)
        ax.text(fi * 2.6 + 0.525, 2.0, fl, ha="center", va="bottom", fontsize=19, color=INK, weight="semibold")
    ax.axhline(1.0, color=ORANGE, lw=3, zorder=1)
    ax.set_xticks(ticks, labs, fontsize=16)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=21)
    ax.set_ylim(0, 2.2)
    ax.tick_params(axis="y", labelsize=20)
    ax.grid(axis="y", color=LIGHT, lw=1, zorder=0)
    ax.legend([Patch(facecolor=HBM_L, edgecolor=HBM), Patch(facecolor=HBM, edgecolor="white"),
               Patch(facecolor="white", edgecolor=HBM, hatch="//"), Line2D([], [], color=INK, lw=1.5),
               Line2D([], [], color=ORANGE, lw=3)],
              ["vs Llama-calibrated B300", "vs B300 × R1's uplift (GPU-favourable)", "coding (plain = chat)",
               "acceptance 0.6–0.8", "HGX B300 = 1"],
              loc="upper center", fontsize=15, ncol=5, frameon=False, bbox_to_anchor=(0.5, 1.16), handlelength=1.6,
              labelcolor=MUTED)
    save(fig, name)


if __name__ == "__main__":
    main()
