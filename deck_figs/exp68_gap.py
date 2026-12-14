"""Slide 'hbm_gap' figure (Shapley factors applied in the order shown; F = B300 measured / model; 'overlap' closes to the B300 reference = our model x R1's measured/model factor) (13 Dec, research; EXP68): where the final HBM designs lose tokens per TB/s against the HGX B300 on
Qwen3-235B coding with speculative decoding on both sides. One quantity: decode tokens/s per TB/s of memory bandwidth, as a
waterfall from the chassis as modelled through the B300's per-byte values (Shapley factors applied in the order shown), the
9-chip / torus residual, to the B300 model and its measured reference (R1-end factor 1.546).
Data: results/EXP68/analysis.json [model]. Run: python3 -B deck_figs/exp68_gap.py
"""
import json

from style import HBM, HBM_L, INK, INK2, LIGHT, MUTED, ORANGE, RES, ORANGE_L, apply, plt, save

FS = 26
STEP = "#D6A6CB"   # r37 visual A M3: darker step bars with a plum edge
ORDER = (("F", None), ("C", "memory efficiency (upper)"), ("A", "compute per byte"),
         ("E", "8 chips on a switch"), ("G", "capacity per TB/s*"), ("D", "busiest-group charge"), ("B", "link bandwidth"))


def steps_for(c):
    f = c["factor"]
    x = c["chassis_tok_per_tbs"]
    ref = c["by_reference"]["r1_end"]["b300_reference_tok_per_tbs"]
    fF = ref / c["b300_model_tok_per_tbs"]
    out = [("chassis as modelled", 0, x, HBM)]
    for t, lab in ORDER:
        nx = x * (fF if t == "F" else f[t])
        # r37 G3: the x1.55 is the B300's measured lead over our model (cause not shown), not "software"
        out.append((lab or f"B300's ×{fF:.2f} lead over our model", x, nx, STEP))
        x = nx
    out.append(("overlap the steps double-count", x, ref, LIGHT))
    out.append((f"HGX B300 reference\n(our model × R1's ×{fF:.2f})", 0, ref, ORANGE))
    return out


def panel(ax, c, title, labels):
    st = steps_for(c)
    n = len(st)
    for i, (lab, lo, hi, col) in enumerate(st):
        y = n - 1 - i
        a, b = min(lo, hi), max(lo, hi)
        ec = HBM if col == STEP else (INK if col == LIGHT else col)
        ax.barh(y, b - a, 0.68, left=a, color=col, edgecolor=ec, linewidth=1.8)
        ax.text(b + 30, y, f"{hi:,.0f}", va="center", fontsize=FS - 4, color=INK)
        if col == LIGHT:   # r37 reader M5: the remainder is overlap between the attributed steps, not a loss
            ax.text(a - 30, y, "not a loss", va="center", ha="right", fontsize=FS - 5, color=INK2, style="italic")
    if labels:
        ax.set_yticks(range(n), [s[0] for s in st][::-1], fontsize=FS - 3, linespacing=0.95)
    else:
        ax.tick_params(axis="y", labelleft=False)
    ax.set_title(title, fontsize=FS, color=INK, loc="left")
    ax.tick_params(axis="x", labelsize=FS - 4)
    ax.set_xlim(0, 2050)
    ax.set_xticks([0, 500, 1000, 1500])   # r37 visual A M3: no 2000 tick, so "2000" and the next panel's "0" never touch
    ax.set_xlabel("decode tokens/s per TB/s", fontsize=FS - 3)


def main(name="exp68_gap"):
    apply()
    d = json.loads((RES / "EXP68" / "analysis.json").read_text())["designs"]
    fig, axes = plt.subplots(1, 2, figsize=(16, 8.2), sharey=True)
    panel(axes[0], d["hbm3e"]["cases"]["qwen3_coding"], "HBM3E per chip", True)
    panel(axes[1], d["hbm4"]["cases"]["qwen3_coding"], "HBM4 9 × 7 per chip", False)
    fig.suptitle("Qwen3-235B coding, 35 tok/s per user, speculative decoding on both sides", x=0.01, ha="left",
                 fontsize=FS - 2, color=INK2)
    fig.tight_layout()
    fig.subplots_adjust(wspace=0.12, top=0.86)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
