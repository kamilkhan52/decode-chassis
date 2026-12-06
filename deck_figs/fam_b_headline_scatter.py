"""fig_headline_scatter (slide `headline`): DeepSeek-R1 at 35 tok/s per user, chassis ÷ HGX B300, tokens/s per purchase $
against throughput per box, one point per overhead/acceptance setting; the preregistered support region shaded.

Data: results/EXP06/run/analysis.csv (experiment 6, symmetric recalibration) rows model=deepseek_v3, tok_s_user=35,
fields per_usd, throughput (as fitted), symmetric_per_usd, symmetric_throughput (shared speed-up) [model];
launch-day attention range: results/EXP07/analysis.json part_a (gpu_equal_overheads) interpolated at eta 0.078 and 0.201,
the ends of the at-launch range in experiments/EXP07_mla_kernel_maturity.md ("defensible at-launch range") [model from
measured]. Support bar (EXP02 prereg): >= 1.5x per $ and >= 0.5x throughput.
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_headline_scatter.py
"""
import json

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from fam_b_common import SETTING_NAMES, close, exp06
from style import BLUE, BLUE_L, INK, INK2, MUTED, RED, RES, SURFACE, apply, save

S = {k: exp06("deepseek_v3", 35, k) for k in SETTING_NAMES}
ge = S["gpu_equal_overheads"]
# INVENTORY §2 EXP06 (35 tok/s/user; per $ as fitted / throughput / shared per $ (throughput)).
close(ge["per_usd"], 1.01, 0.006, "GPU-equal per $")
close(ge["throughput"], 0.33, 0.006, "GPU-equal throughput")
close(ge["symmetric_per_usd"], 1.57, 0.006, "GPU-equal shared per $")
close(ge["symmetric_throughput"], 0.51, 0.006, "GPU-equal shared throughput")
for k, (pu, th) in {"optimistic_overheads": (1.23, 0.40), "base": (1.08, 0.35), "reference": (0.89, 0.34),
                    "sober": (0.79, 0.30), "as_measured_rtx_pro": (0.43, 0.17), "reference_alpha_low": (0.74, None),
                    "reference_alpha_high": (1.09, None)}.items():
    close(S[k]["per_usd"], pu, 0.006, f"{k} per $")
    if th is not None:
        close(S[k]["throughput"], th, 0.006, f"{k} throughput")
# shared-error readings inside the support region (brief §E9): design case 1.68x at 0.54x, optimistic 1.90x at 0.61x.
for k, (pu, th) in {"base": (1.68, 0.54), "optimistic_overheads": (1.90, 0.61)}.items():
    close(S[k]["symmetric_per_usd"], pu, 0.006, f"{k} shared per $")
    close(S[k]["symmetric_throughput"], th, 0.006, f"{k} shared throughput")

pa = [r for r in json.loads((RES / "EXP07" / "analysis.json").read_text())["part_a"]
      if r["setting"] == "gpu_equal_overheads"]


def at_eta(eta, key):
    pts = sorted((r["eta_attn"], r[key]) for r in pa)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= eta <= x1:
            return y0 + (eta - x0) / (x1 - x0) * (y1 - y0)
    raise ValueError(eta)


# draft (MTP) acceptance of the two acceptance variants, parsed from tools/exp04_slide.py setting labels.
import re
ACC = {k: v for k, v in re.findall(r'"(reference_alpha_(?:low|high))": "Reference, MTP acceptance ([0-9.]+)"',
                                    (RES.parent / "tools" / "exp04_slide.py").read_text())}
assert ACC == {"reference_alpha_low": "0.62", "reference_alpha_high": "0.79"}, ACC

launch = [(at_eta(e, "throughput"), at_eta(e, "per_usd")) for e in (0.078, 0.201)]
close(launch[0][1], 0.45, 0.006, "launch-day low per $")
close(launch[1][1], 0.78, 0.006, "launch-day high per $")

apply()
fig, ax = plt.subplots(figsize=(17, 6.4))
X0, X1, Y0, Y1 = 0.0, 0.97, 0.2, 2.0
ax.add_patch(Rectangle((0.5, 1.5), X1 - 0.5, Y1 - 1.5, color="#fbe3e2", lw=0, zorder=0))
ax.plot([0.5, 0.5, X1], [Y1, 1.5, 1.5], color=RED, lw=2.4, ls=(0, (5, 3)), zorder=1)
ax.text(0.006, 1.97, "Shaded: support bar, ≥ 1.5× per purchase $\nand ≥ 0.5× throughput", color=RED, fontsize=24,
        ha="left", va="top")
ax.axhline(1.0, color=INK2, lw=2.0, zorder=1)
ax.text(0.006, 1.02, "parity", color=INK2, fontsize=24, ha="left", va="bottom")

ax.text(0.006, 1.62, "Hollow: same speed-up given to both sides", color=BLUE, fontsize=24, ha="left",
        va="center")

# launch-day range (EXP07): red segment
(lx0, ly0), (lx1, ly1) = launch
ax.plot([lx0, lx1], [ly0, ly1], color=RED, lw=6, solid_capstyle="round", zorder=2)
ax.text(0.006, 0.70, f"At launch (attention\nsoftware): {ly0:.2f}–{ly1:.2f}×", color=RED, fontsize=24,
        ha="left", va="bottom", bbox=dict(fc="#FBFBF8", ec="none", pad=1), zorder=6)

# shared-error reading of the headline setting
ax.annotate("", (ge["symmetric_throughput"], ge["symmetric_per_usd"]), (ge["throughput"], ge["per_usd"]),
            arrowprops=dict(arrowstyle="-|>", color=BLUE, lw=2.2, mutation_scale=26, shrinkA=14, shrinkB=16,
                            connectionstyle="arc3,rad=-0.35"), zorder=3)
ax.scatter([ge["symmetric_throughput"]], [ge["symmetric_per_usd"]], s=420, facecolors=SURFACE, edgecolors=BLUE,
           linewidths=3.5, zorder=4)
ax.annotate(f"GPU-equal: {ge['symmetric_per_usd']:.2f}× at {ge['symmetric_throughput']:.2f}×",
            (ge["symmetric_throughput"], ge["symmetric_per_usd"]), xytext=(0.635, 1.40), ha="left", va="center",
            fontsize=24, color=BLUE, linespacing=1.0,
            arrowprops=dict(arrowstyle="-", color=BLUE, lw=1.3, shrinkA=4, shrinkB=12), zorder=6)

# shared-error readings of the design case and optimistic settings (the only other readings inside the support region):
# full-size hollow markers at their real throughput, labels on leader lines (review r1 visual 15).
for k, name, xy in (("base", "Design case", (0.635, 1.70)), ("optimistic_overheads", "Optimistic", (0.635, 1.90))):
    r = S[k]
    ax.scatter([r["symmetric_throughput"]], [r["symmetric_per_usd"]], s=420, facecolors=SURFACE, edgecolors=BLUE,
               linewidths=3.5, zorder=4)
    ax.annotate(f"{name}: {r['symmetric_per_usd']:.2f}× at {r['symmetric_throughput']:.2f}×",
                (r["symmetric_throughput"], r["symmetric_per_usd"]), xytext=xy, ha="left", va="center", fontsize=24,
                color=BLUE, arrowprops=dict(arrowstyle="-", color=BLUE, lw=1.3, shrinkA=4, shrinkB=12), zorder=6)

# settings (as fitted)
others = [k for k in SETTING_NAMES if k != "gpu_equal_overheads"]
ax.scatter([S[k]["throughput"] for k in others], [S[k]["per_usd"] for k in others], s=200, color=BLUE_L,
           edgecolors=BLUE, linewidths=1.8, zorder=3)
ax.scatter([ge["throughput"]], [ge["per_usd"]], s=520, color=BLUE, edgecolors=SURFACE, linewidths=2.5, zorder=5)
ax.annotate(f"GPU-equal (headline):\n{ge['per_usd']:.2f}× at {ge['throughput']:.2f}×",
            (ge["throughput"], ge["per_usd"]), xytext=(0.30, 1.33), color=BLUE, fontsize=26, fontweight="bold",
            ha="right", va="center", arrowprops=dict(arrowstyle="-", color=BLUE, lw=1.4, shrinkA=4, shrinkB=12))

lab = {  # setting -> (text x, text y, ha)
    "optimistic_overheads": (0.44, 1.235, "left"),
    "base": (0.44, 1.10, "left"),
    "reference": (0.44, 0.92, "left"),
    "sober": (0.44, 0.76, "left"),
    "reference_alpha_low": (0.44, 0.60, "left"),
    "as_measured_rtx_pro": (0.185, 0.31, "left"),
}
for k, (tx, ty, ha) in lab.items():
    r = S[k]
    name = SETTING_NAMES[k]
    if k == "base":
        name = f"Design case {r['per_usd']:.2f}×"
    elif k == "reference":  # draft-acceptance variants are on the REFERENCE setting (review r1 accuracy 7)
        hi = S["reference_alpha_high"]
        name = f"Reference {r['per_usd']:.2f}× (draft acceptance {ACC['reference_alpha_high']}: {hi['per_usd']:.2f}×)"
    elif k == "reference_alpha_low":
        name = f"Reference, draft acceptance {ACC['reference_alpha_low']}: {r['per_usd']:.2f}×"
    else:
        name = f"{name} {r['per_usd']:.2f}×"
    ax.annotate(name, (r["throughput"], r["per_usd"]), xytext=(tx, ty), ha=ha, va="center", fontsize=24, color=INK2,
                arrowprops=dict(arrowstyle="-", color=MUTED, lw=1.2, shrinkA=4, shrinkB=9),
                bbox=dict(fc="#FBFBF8", ec="none", pad=1))

ax.set_xlim(X0, X1)
ax.set_ylim(Y0, Y1)
ax.set_xticks([0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9], ["0"] + [f"{v / 10:.1f}×" for v in range(1, 10)])
ax.set_yticks([0.5, 1.0, 1.5, 2.0], ["0.5×", "1.0×", "1.5×", "2.0×"])
ax.set_xlabel("Throughput per box (same 10U, 14 kW), chassis ÷ HGX B300")
ax.set_ylabel("Tokens/s per purchase $,\nchassis ÷ HGX B300")
save(fig, "fig_headline_scatter")
