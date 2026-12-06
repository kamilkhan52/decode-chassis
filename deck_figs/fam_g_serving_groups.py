"""fig_serving_groups.png (EXP31, EXP32): DeepSeek-R1 serving check with the busiest attention group charged.

Left: serving adjustment, chassis ÷ B300 (geometric mean of the Mooncake chat and tools traces), against sequences per
attention group, for every layout EXP31 replayed; tensor-parallel layouts (no groups) at the right edge. Hollow ring =
the layout the steady-state evaluator picks. Right: four-year-dollar score ÷ HGX B300 for the three G5 seed designs:
steady state, corrected at the evaluator's layout, corrected at the best layout.
Data: results/EXP31/analysis.json, results/EXP31/layouts.json (read-only). FIG_OUT overrides the output folder.
"""
import json
import math
import os
from pathlib import Path

import style
from style import BLUE, GRID, INK, INK2, MUTED, RED, VIOLET, TEAL, apply, plt, save

if os.environ.get("FIG_OUT"):
    style.OUT = Path(os.environ["FIG_OUT"])
apply()
RES = style.RES
A = json.loads((RES / "EXP31/analysis.json").read_text())["rows"]
L = json.loads((RES / "EXP31/layouts.json").read_text())
D = {"custom_2x2_48x16": ("Custom memory, logic split 2×2", VIOLET),
     "custom_1die_36x20": ("Custom memory, one logic die", TEAL),
     "gddr7_leader": ("GDDR7", BLUE)}


def close(v, e, what, tol=0.002):
    assert abs(v - e) <= tol, f"{what}: file {v}, expected {e}"


fig, (ax, bx) = plt.subplots(1, 2, figsize=(17, 7.4), gridspec_kw=dict(width_ratios=[1.35, 1]))
TPX = 140
for key, (label, color) in D.items():
    xs, ys = [], []
    for i, r in enumerate(L[key]["rows"]):
        f = r["factor"]
        x = TPX if not r["grouped"] else r["seqs_per_group"]
        ax.plot(x, f, "o", markersize=19, color=color, markeredgecolor="white", markeredgewidth=2, zorder=3)
        if i == 0:
            ax.plot(x, f, "o", markersize=31, markerfacecolor="none", markeredgecolor=INK, markeredgewidth=2.5, zorder=4)
        if r["grouped"]:
            xs.append(x); ys.append(f)
close(L["custom_2x2_48x16"]["rows"][0]["factor"], 0.499, "2x2 evaluator layout")
close(L["gddr7_leader"]["best_factor"], 1.041, "GDDR7 best")
ax.axhline(1.0, color=INK2, linewidth=2.2, zorder=1)
ax.axvline(100, color=GRID, linewidth=2)
ax.set_xscale("log")
ax.set_xticks([10, 20, 40, 80, TPX], ["10", "20", "40", "80", "no\ngroups"])
ax.minorticks_off()
ax.set_xlim(8, 185)
ax.set_ylim(0.25, 1.15)
ax.set_yticks([0.4, 0.6, 0.8, 1.0])
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}×"))
ax.set_xlabel("Sequences per attention group (log scale)")
ax.set_ylabel("Serving adjustment,\nchassis ÷ B300")
ax.grid(axis="y", color=GRID)
from matplotlib.lines import Line2D
hs = [Line2D([], [], marker="o", linestyle="", markersize=17, color=c, markeredgecolor="white", label=l)
      for l, c in D.values()]
hs.append(Line2D([], [], marker="o", linestyle="", markersize=24, markerfacecolor="none", markeredgecolor=INK,
                 markeredgewidth=2.5, label="layout the steady-state model picks"))
ax.legend(handles=hs, loc="upper center", bbox_to_anchor=(0.5, 1.36), ncol=2, fontsize=21, handletextpad=0.2,
          columnspacing=0.8)

# Right: scores
names = list(D)
steady = [A[k]["score"] for k in names]
corr = [A[k]["corrected"] for k in names]
best = [L[k]["corrected_best_layout"] for k in names]
close(steady[0], 0.6451, "2x2 steady"); close(best[2], 0.5818, "GDDR7 best-layout corrected", 0.0002)
w = 0.26
for i, k in enumerate(names):
    c = D[k][1]
    bx.bar(i - w, steady[i], w, color=c, alpha=0.25, edgecolor=c, linewidth=2)
    bx.bar(i, corr[i], w, color=c, alpha=0.55, edgecolor=c, linewidth=2)
    bx.bar(i + w, best[i], w, color=c, edgecolor=c, linewidth=2)
    bx.text(i + w, best[i] + 0.012, f"{best[i]:.2f}", ha="center", va="bottom", fontsize=24, color=INK)
    bx.text(i - w, steady[i] + 0.012, f"{steady[i]:.2f}", ha="center", va="bottom", fontsize=22, color=MUTED)
bx.set_xticks(range(3), ["Split\ncustom", "One-die\ncustom", "GDDR7"])
bx.set_ylim(0, 0.78)
bx.set_yticks([0, 0.2, 0.4, 0.6])
bx.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:g}×"))
bx.set_ylabel("Tokens per 4-year $\n÷ HGX B300")
bx.grid(axis="y", color=GRID)
from matplotlib.patches import Patch
bx.legend(handles=[Patch(facecolor=MUTED, alpha=0.25, edgecolor=MUTED, label="steady state"),
                   Patch(facecolor=MUTED, alpha=0.55, edgecolor=MUTED, label="busiest group, model's layout"),
                   Patch(facecolor=MUTED, edgecolor=MUTED, label="busiest group, best layout")],
          loc="upper center", bbox_to_anchor=(0.5, 1.36), fontsize=21, ncol=1, handlelength=1.2)
fig.subplots_adjust(left=0.12, right=0.99, bottom=0.2, top=0.74, wspace=0.3)
save(fig, "fig_serving_groups", tight=False)
