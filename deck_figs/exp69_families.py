"""Slide 'spec_search' figure (13 Dec, research; EXP69 close-out): best design of each memory family under the speculation-aware
objective (evaluator v5.8: tokens per four-year $ over DeepSeek-R1, Qwen3-235B, Llama-70B at 8k/1k and DeepSeek-V3.2 at 128k,
drafts on both sides, builder's margin 0.5, GPU-favourable references), HGX B300 = 1 with its bar shown. The HBM3E bar is the
robust setting (330 FLOP/byte; full mesh of 8 chips, the 9-chip torus as a second bar). Black ticks: the same family's best
without drafts in the objective (v5.7).
15 Dec (EXP69 addendum 3): open diamonds on the two HBM3E bars mark the same design at the central references (Qwen3 x1.3256,
EXP57; Llama calibrated without borrowed factor, EXP52 C_trt): every bar scales by the same constant.
Data: results/EXP69/refined.json (corrected, table), torus_330_check.json, alt_refs.json [model]. Run: python3 -B deck_figs/exp69_families.py
"""
import json

from style import BLUE, HBM, INK, INK2, MUTED, ORANGE, RES, VIOLET, apply, plt, save

FS = 26


def main():
    apply()
    d = json.loads((RES / "EXP69/refined.json").read_text())
    t = json.loads((RES / "EXP69/torus_330_check.json").read_text())
    alt = json.loads((RES / "EXP69/alt_refs.json").read_text())["designs"]
    c, tab = d["corrected"], d["table"]
    rows = [("HGX\nB300", 1.0, None, ORANGE),
            ("HBM3E 8\nmesh", t["hbm3e_mesh@330"]["score"], tab["hbm3e"]["v57_best"], HBM),
            ("HBM3E 9\ntorus", t["hbm3e_torus@330"]["score"], None, HBM),
            ("HBM4\nper chip", c["hbm4"]["best"]["score"], tab["hbm4"]["v57_best"], "#c98bb9"),
            ("GDDR7\nchiplets", c["gddr7_fanout"]["best"]["score"], tab["gddr7_fanout"]["v57_best"], BLUE),
            ("GDDR7\non chip", tab["gddr7"]["v58_best"], tab["gddr7"]["v57_best"], "#8fb8ea"),
            ("custom\nmemory", tab["custom_dram"]["v58_best"], tab["custom_dram"]["v57_best"], VIOLET)]
    fig, ax = plt.subplots(figsize=(14.6, 6.74))   # r39: shown at 1170 px, text >= 24 px
    for i, (lab, v, old, col) in enumerate(rows):
        ax.bar(i, v, 0.62, color=col)
        ax.text(i, min(v, old or 9) - 0.11, f"{v:.2f}", ha="center", fontsize=FS + 2, color=INK if col == "#8fb8ea" else "white", weight="bold")   # r39: contrast on the light bar
        if old is not None:
            ax.plot([i - 0.3, i + 0.3], [old, old], color=INK, lw=4)
    for i, nm in ((1, "hbm3e_mesh"), (2, "hbm3e_torus")):
        v = alt[nm]["both_central"]["combined_score"]
        ax.plot(i, v, marker="D", ms=17, mfc="white", mec=INK, mew=3, zorder=5)
        ax.text(i, v + 0.06, f"{v:.2f}", ha="center", va="bottom", fontsize=FS - 2, color=INK)
    ax.axhline(1.0, color=INK2, lw=2)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([r[0] for r in rows], fontsize=FS - 3)
    ax.set_ylim(0, 1.42)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=FS)
    ax.yaxis.grid(True)
    ax.plot([3.45, 3.85], [1.18, 1.18], color=INK, lw=4)
    ax.text(3.95, 1.18, "family best, no drafts in objective", va="center", fontsize=FS - 4, color=INK2)
    ax.plot(3.65, 1.33, marker="D", ms=15, mfc="white", mec=INK, mew=3)
    ax.text(3.95, 1.33, "B300 at central Qwen3, Llama refs", va="center", fontsize=FS - 4, color=INK2)
    save(fig, "exp69_families")


if __name__ == "__main__":
    main()
