"""Slide 'search' / 'hbm_gap' figure (13 Dec, research; EXP69 close-out): the best HBM3E chassis under the speculation-aware
objective (v5.8: tokens per four-year $ ÷ HGX B300, drafts on both sides, margin 0.5, GPU-favourable references) against compute
per byte, for the full mesh of 8 chips and the 9-chip torus (8 stacks of 24 GB per chip). Above 330 FLOP/byte the die is too large
under the unfavourable-inputs held-out set, so the robust leader sits at 330.
Data: results/EXP69/torus_330_check.json, fpb_unfav_check.json [model]. Run: python3 -B deck_figs/exp69_robust.py
"""
import json

from style import HBM, HBM_L, INK, MUTED, ORANGE, RED, RES, apply, plt, save

FS = 26


def main():
    apply()
    d = json.loads((RES / "EXP69" / "torus_330_check.json").read_text())
    fig, ax = plt.subplots(figsize=(16, 9))
    for name, col, lab in (("hbm3e_mesh", HBM, "full mesh of 8 chips"), ("hbm3e_torus", HBM_L, "9 chips on a torus")):
        xs = sorted(int(k.split("@")[1]) for k in d if k.startswith(name + "@"))
        ys = [d[f"{name}@{x}"]["score"] for x in xs]
        ax.plot(xs, ys, "-o", color=col, lw=5, ms=12, label=lab)
        ax.annotate(f"{d[f'{name}@330']['score']:.2f}", (330, d[f"{name}@330"]["score"]), textcoords="offset points",
                    xytext=(-20, 18 if name.endswith("mesh") else -40), fontsize=FS, color=INK, weight="bold")
    ax.axvspan(335, 385, color=RED, alpha=0.08)
    ax.text(337, 0.985, "die too large if every\ninput is unfavourable", fontsize=FS - 4, color=RED, va="top")
    ax.axhline(1.0, color=ORANGE, lw=3, ls="--")
    ax.text(301, 1.003, "HGX B300 = 1.0", fontsize=FS - 4, color=ORANGE)
    ax.set_xlim(295, 385)
    ax.set_ylim(0.88, 1.02)
    ax.set_xlabel("compute per byte of memory bandwidth (FLOP/byte)", fontsize=FS)
    ax.set_ylabel("tokens per four-year $, chassis ÷ B300", fontsize=FS)
    ax.tick_params(labelsize=FS - 4)
    ax.legend(fontsize=FS - 4, loc="lower right", frameon=False)
    ax.text(296, 0.882, "[model] EXP69, evaluator v5.8; 8 HBM3E stacks of 24 GB per chip", fontsize=FS - 8, color=MUTED)
    save(fig, "exp69_robust")


if __name__ == "__main__":
    main()
