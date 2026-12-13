"""Slide 'hbm_gap' figure (Shapley factors applied in the order shown; F = B300 measured / model; 'rest' closes to the B300's measured reference) (13 Dec, research; EXP68): where the final HBM designs lose tokens per TB/s against the HGX B300 on
Qwen3-235B coding with speculative decoding on both sides. One quantity: decode tokens/s per TB/s of memory bandwidth, as a
waterfall from the chassis as modelled through the B300's per-byte values (Shapley factors applied in the order shown), the
9-chip / torus residual, to the B300 model and its measured reference (R1-end factor 1.546).
Data: results/EXP68/analysis.json [model]. Run: python3 -B deck_figs/exp68_gap.py
"""
import json

from style import HBM, HBM_L, INK, LIGHT, MUTED, ORANGE, RES, ORANGE_L, apply, plt, save

FS = 26
ORDER = (("F", "GPU's measured software"), ("C", "memory efficiency (upper)"), ("A", "compute per byte"),
         ("E", "8 chips on a switch"), ("G", "capacity per TB/s*"), ("D", "busiest-group charge"), ("B", "link bandwidth"))


def steps_for(c):
    f = c["factor"]
    x = c["chassis_tok_per_tbs"]
    ref = c["by_reference"]["r1_end"]["b300_reference_tok_per_tbs"]
    fF = ref / c["b300_model_tok_per_tbs"]
    out = [("chassis as modelled", 0, x, HBM)]
    for t, lab in ORDER:
        nx = x * (fF if t == "F" else f[t])
        out.append((lab, x, nx, HBM_L))
        x = nx
    out.append(("remainder", x, ref, LIGHT))
    out.append(("HGX B300 (measured)", 0, ref, ORANGE))
    return out


def panel(ax, c, title, labels):
    st = steps_for(c)
    n = len(st)
    for i, (lab, lo, hi, col) in enumerate(st):
        y = n - 1 - i
        a, b = min(lo, hi), max(lo, hi)
        ax.barh(y, b - a, 0.68, left=a, color=col, edgecolor=INK if col == LIGHT else col, linewidth=1.5)
        ax.text(b + 30, y, f"{hi:,.0f}", va="center", fontsize=FS - 4, color=INK)
    if labels:
        ax.set_yticks(range(n), [s[0] for s in st][::-1], fontsize=FS - 3)
    else:
        ax.tick_params(axis="y", labelleft=False)
    ax.set_title(title, fontsize=FS, color=INK, loc="left")
    ax.tick_params(axis="x", labelsize=FS - 4)
    ax.set_xlim(0, 2050)
    ax.set_xlabel("decode tokens/s per TB/s", fontsize=FS - 3)


def main(name="exp68_gap"):
    apply()
    d = json.loads((RES / "EXP68" / "analysis.json").read_text())["designs"]
    fig, axes = plt.subplots(1, 2, figsize=(15, 7.2), sharey=True)
    panel(axes[0], d["hbm3e"]["cases"]["qwen3_coding"], "HBM3E per chip", True)
    panel(axes[1], d["hbm4"]["cases"]["qwen3_coding"], "HBM4 per chip", False)
    fig.tight_layout()
    fig.subplots_adjust(wspace=0.08)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
