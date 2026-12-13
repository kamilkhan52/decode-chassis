"""Slide 'hbm_gap' figure (13 Dec, research; EXP68): where the final HBM designs lose tokens per TB/s against the HGX B300 on
Qwen3-235B coding with speculative decoding on both sides. One quantity: decode tokens/s per TB/s of memory bandwidth, as a
waterfall from the chassis as modelled through the B300's per-byte values (Shapley factors applied in the order shown), the
9-chip / torus residual, to the B300 model and its measured reference (R1-end factor 1.546).
Data: results/EXP68/analysis.json [model]. Run: python3 -B deck_figs/exp68_gap.py
"""
import json

from style import HBM, HBM_L, INK, LIGHT, MUTED, ORANGE, RES, ORANGE_L, apply, plt, save

FS = 21
ORDER = (("C", "memory\nefficiency"), ("A", "compute\nper byte"),
         ("G", "capacity\nper TB/s"), ("D", "group\ncharge"))


def panel(ax, c, fam, title):
    f = c["factor"]
    x = c["chassis_tok_per_tbs"]
    steps = [("chassis", 0, x, HBM)]
    for t, lab in ORDER:
        nx = x * f[t]
        steps.append((lab, x, nx, HBM_L))
        x = nx
    nx = c["b300_model_tok_per_tbs"]
    steps.append(("9 chips,\ntorus*", x, nx, LIGHT))
    x = nx
    steps.append(("B300\nmodel", 0, x, ORANGE_L))
    ref = c["by_reference"]["r1_end"]["b300_reference_tok_per_tbs"]
    steps.append(("B300\nmeasured", 0, ref, ORANGE))
    for i, (lab, lo, hi, col) in enumerate(steps):
        ax.bar(i, hi - lo, 0.7, bottom=lo, color=col, edgecolor=INK if col == LIGHT else col, linewidth=1.5)
        ax.text(i, max(lo, hi) + 25, f"{hi:,.0f}", ha="center", va="bottom", fontsize=FS - 3, color=INK)
    ax.set_xticks(range(len(steps)), [s[0] for s in steps], fontsize=FS - 2, rotation=0)
    ax.set_title(title, fontsize=FS, color=INK, loc="left")
    ax.tick_params(axis="y", labelsize=FS - 2)
    ax.set_ylim(0, 1450)


def main(name="exp68_gap"):
    apply()
    d = json.loads((RES / "EXP68" / "analysis.json").read_text())["designs"]
    fig, axes = plt.subplots(2, 1, figsize=(13, 9.6))
    panel(axes[0], d["hbm3e"]["cases"]["qwen3_coding"], "hbm3e", "HBM3E per chip (74 TB/s)")
    panel(axes[1], d["hbm4"]["cases"]["qwen3_coding"], "hbm4", "HBM4 per chip (129 TB/s)")
    for ax in axes:
        ax.set_ylabel("decode tokens/s\nper TB/s", fontsize=FS - 2)
    fig.tight_layout()
    fig.subplots_adjust(hspace=0.55)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
