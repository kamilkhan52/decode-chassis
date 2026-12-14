"""Slide 'traffic_lengths' figure (13 Dec, research; EXP70): share of mean-length goodput each system keeps when requests have
their real lengths (Qwen3-235B, Bailian chat and coding windows, 35 tok/s per user), for step tables without draft tokens and
with them. Bars = AISim replay; black ticks = the two-effect predictor (long requests in flight + busiest attention group).
The pale HBM4 bar is the HBM4 seed design's table (EXP45), the dark one the EXP69 HBM4 torus at 210 FLOP/byte.
The B300's with-drafts coding cell is capacity-bound in AISim (not a speed-limited cell): drawn hollow at the predictor's value.
Data: results/EXP51/cells.json, results/EXP69/replay.json, results/EXP70/mechanism.json, aisim_drafts.json [sim; model ticks].
Run: python3 -B deck_figs/exp70_traffic_lengths.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, INK2, MUTED, ORANGE, ORANGE_L, RES, apply, plt, save

FS = 26
SYS = [("b300", "b300_table", "HGX B300", ORANGE, ORANGE_L),
       ("hbm3e_torus9_330", "hbm3e_torus9", "HBM3E\n9 chips", HBM, HBM_L),
       ("hbm3e_mesh8_330", "hbm3e_mesh8", "HBM3E\n8 chips", HBM, HBM_L),
       ("hbm4_torus9_210", "hbm4_seed", "HBM4\n9 chips", "#c98bb9", "#f1e2ec")]


def main():
    apply()
    mech = json.loads((RES / "EXP70/mechanism.json").read_text())["cells"]
    ad = json.loads((RES / "EXP70/aisim_drafts.json").read_text())
    fig, axes = plt.subplots(1, 2, figsize=(18.6, 8.6), sharey=True)
    for ax, (tr, title) in zip(axes, (("bltraceA", "chat traffic (2.2k tokens in)"), ("blcoder", "coding traffic (5.8k tokens in)"))):
        for i, (kd, km, lab, col, col_l) in enumerate(SYS):
            m = mech[f"{km}|{tr}"]
            a0, p0 = 100 * m["aisim_factor"], 100 * m["pred_factor"]
            row = ad[kd]
            ok = all((row["cells"][f"{tr}|{x}"]["window_share"] or 0) >= 0.5 for x in ("trace", "synthetic"))
            a1, p1 = 100 * row["aisim_factor"][tr], 100 * row["predictor"][tr]["factor"]
            x0, x1 = i - 0.2, i + 0.2
            ax.bar(x0, a0, 0.38, color=col_l, edgecolor=col, lw=2)
            ax.plot([x0 - 0.17, x0 + 0.17], [p0, p0], color=INK, lw=4)
            ax.text(x0, max(a0, p0) + 1.2, f"{a0:.0f}", ha="center", fontsize=FS - 2, color=INK2)
            if ok:
                ax.bar(x1, a1, 0.38, color=col)
                ax.text(x1, max(a1, p1) + 1.2, f"{a1:.0f}", ha="center", fontsize=FS - 2, color=INK, weight="bold")
            else:
                ax.bar(x1, p1, 0.38, color="none", edgecolor=col, lw=2.5, ls="--")
                ax.text(x1, p1 + 1.2, f"{p1:.0f}*", ha="center", fontsize=FS - 2, color=INK2)
            ax.plot([x1 - 0.17, x1 + 0.17], [p1, p1], color=INK, lw=4)
        ax.set_xticks(range(len(SYS)))
        ax.set_xticklabels([s[2] for s in SYS], fontsize=FS - 2)
        ax.set_title(title, fontsize=FS, color=INK, pad=14)
        ax.set_ylim(60, 104)
        ax.yaxis.grid(True)
    axes[0].set_ylabel("goodput kept with real request\nlengths (% of mean-length goodput)", fontsize=FS)
    h = [plt.Rectangle((0, 0), 1, 1, fc="#e6e5df", ec=INK2, lw=2), plt.Rectangle((0, 0), 1, 1, fc=INK2),
         plt.Line2D([0], [0], color=INK, lw=4)]
    fig.legend(h, ["replay, no draft tokens in the table", "replay, draft tokens in the table", "predicted from lengths alone"],
               loc="lower center", ncol=3, fontsize=FS - 3, frameon=False, bbox_to_anchor=(0.5, -0.005))
    fig.text(0.995, 0.085, "* B300 coding with drafts: capacity-bound in the replay, predictor shown. HBM4 pale bar: the earlier HBM4 design (seed).", ha="right", fontsize=FS - 8, color=MUTED)
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    save(fig, "exp70_traffic_lengths", tight=False)


if __name__ == "__main__":
    main()
