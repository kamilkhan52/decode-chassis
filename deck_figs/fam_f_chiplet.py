"""fig_chiplet.png (EXP27-28): splitting the survivor's 1,053 mm² logic die into chiplets.

Left: score, chassis ÷ HGX B300 decode tokens per four-year $, per layout. Dot = mid inputs on organic substrate
(results/EXP27/analysis.json -> variants.ours_mid["d2d_0.1"][<key>].score); whisker = every wafer/D0 variant, D2D
allowance (5-20 %) and package (organic, fan-out, silicon interposer) the file holds for that layout [model + sim,
Chiplet Actuary 42dd5de].
Right: worst memory-link centreline route per layout, at exact EXP27 sizing (results/EXP28/analysis.json ->
layouts[<name>].x16_minimum.worst_centreline_mm) and at the smallest scale-up that passes the review's bump-to-bump
limit (25 - 2 x 1.54 = 21.92 mm). The scaled values are quoted from the EXP28 note addendum (985275e); this script
recomputes them with tools/exp28_split_reach.assign and fails if they drift by more than 0.05 mm.
"""
import math
import sys

from fam_e_common import close, load
from style import (VIOLET, GRID, INK, INK2, LIGHT, MUTED, ORANGE, ORANGE_L, RED, REPO, SURFACE, apply, plt,
                   save)
from matplotlib.ticker import FuncFormatter
from matplotlib.patches import Rectangle

sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO))
import exp28_split_reach as E  # noqa: E402

VIOLET_L = "#ddd8f6"   # custom memory is a search-track design: violet, as on the other search slides
apply()
e27 = load("EXP27/analysis.json")
e28 = load("EXP28/analysis.json")
BUMP_LIMIT = 25.0 - 2 * 1.54          # independent review correction C1
REACH = e28["inputs"]["reach_mm"]
close(REACH, 25.0, 1e-9, "reach")

# label, EXP27 key, EXP27 layout suffix, EXP28 layout, (grid cols, rows), scale-up and worst route from EXP28 addendum
ROWS = [("One die, 1,053 mm²", "monolithic_1053_OS", "monolithic_1053", None, (1, 1), None, None, 0.676),
        ("2 chiplets × 468 mm²", "split2_OS_468", "split2_", "1x2_468", (2, 1), 1.10, 21.76, 0.722),
        ("2×2 chiplets × 263 mm²", "split4_OS_263", "split4_", "2x2_263", (2, 2), 1.02, 21.71, 0.725),
        ("Row of 4 × 192 mm²", "split4_OS_192", "split4_", "1x4_192", (4, 1), 1.12, 21.72, 0.744)]

fig = plt.figure(figsize=(17, 5.9))
gs = fig.add_gridspec(1, 3, width_ratios=[0.9, 4.1, 4.1], wspace=0.08)
axs, ax1, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1]), fig.add_subplot(gs[2])
ys = list(range(len(ROWS)))

for y, (label, key, pre, lay, (cx, cy), scale, worst_s, mid_q) in zip(ys, ROWS):
    mid = close(e27["variants"]["ours_mid"]["d2d_0.1"][key]["score"], mid_q, 0.0006, f"{key} mid")
    suffix = key.split("_")[-1]
    vals = [c[k]["score"] for var in e27["variants"].values() for c in var.values() for k in c
            if (k == key if pre.startswith("mono") else (k.startswith(pre) and k.endswith("_" + suffix)))]
    col = INK2 if pre.startswith("mono") else VIOLET
    coll = LIGHT if pre.startswith("mono") else VIOLET_L
    ax1.plot([min(vals), max(vals)], [y, y], color=coll, linewidth=14, solid_capstyle="round", zorder=1)
    ax1.plot(mid, y, "o", color=col, markersize=20, zorder=3)
    ax1.text(max(vals) + 0.016, y, f"{mid:.3f}×", ha="left", va="center", color=INK, fontsize=26)
    # layout sketch: chiplets drawn to their own aspect, all in a 1 x 0.7 box
    w, h = 0.8 / cx, 0.56 / cy
    if cx == 4:
        h = 0.2
    for i in range(cx):
        for j in range(cy):
            x0 = 0.1 + i * w
            y0 = y - (h * cy) / 2 + j * h
            axs.add_patch(Rectangle((x0 + 0.02, y0 + 0.02), w - 0.04, h - 0.04,
                                    facecolor=LIGHT if cx == 1 else VIOLET_L, edgecolor=INK2 if cx == 1 else VIOLET,
                                    linewidth=2))
    if lay is None:
        ax2.text(20.22, y, "not laid out", va="center", ha="left", color=MUTED, fontsize=22, style="italic",
                 bbox=dict(facecolor=SURFACE, edgecolor="none", pad=2), zorder=4)
        continue
    exact = e28["layouts"][lay]["x16_minimum"]["worst_centreline_mm"]
    W, H = e28["layouts"][lay]["outline_mm"]
    f = math.sqrt(scale)
    recomputed = E.assign(W * f, H * f, "typical_density")["worst_centreline_mm"]
    close(recomputed, worst_s, 0.05, f"{lay} at {scale}x area")
    if abs(exact - worst_s) >= 0.15:
      ax2.annotate("", xy=(worst_s, y), xytext=(exact, y),
                 arrowprops=dict(arrowstyle="-|>", color=VIOLET, lw=3, mutation_scale=28, shrinkA=14, shrinkB=12))
    dy = 0.36 if abs(exact - worst_s) < 0.15 else 0.0   # 2x2: exact and scaled routes nearly coincide
    ax2.plot(exact, y - dy, "o", markersize=16, markerfacecolor="none", markeredgecolor=RED, markeredgewidth=3.5,
             zorder=4)
    ax2.plot(worst_s, y, "o", markersize=16, color=VIOLET, zorder=3)
    fails_port = "fail" in str(e28["layouts"][lay]["typical_density"]["faces"])
    txt = "exact size: link edge\n0.5 % too short" if exact <= BUMP_LIMIT else f"{exact:.2f} exact"
    ax2.text(max(exact + 0.28, BUMP_LIMIT + 0.12), y, txt, va="center", ha="left", color=RED, fontsize=26)
    ax2.text(worst_s - 0.3, y, f"+{round((scale - 1) * 100):d} % area", va="center", ha="right", color=VIOLET,
             fontsize=26)

axs.set_xlim(0, 1)
axs.set_ylim(len(ROWS) - 0.5, -2.55)
axs.axis("off")
for ax in (ax1, ax2):
    ax.set_ylim(len(ROWS) - 0.5, -2.55)
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
ax1.set_yticks(ys, [r[0] for r in ROWS])
ax1.tick_params(axis="y", length=0, pad=10, labelsize=26, labelcolor=INK)
ax2.set_yticks([])

ax1.set_xlim(0.60, 1.04)
ax1.set_xticks([0.6, 0.7, 0.8, 0.9, 1.0])
ax1.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))
ax1.axvline(1.0, color=INK2, linewidth=2.6, zorder=2)
ax1.text(0.99, -1.78, "parity", ha="right", va="center", color=INK2, fontsize=26)
ax1.set_xlabel("Chassis ÷ HGX B300,\ntokens per four-year $", fontsize=26)

ax2.set_xlim(20.2, 25.8)
ax2.set_xticks([21, 22, 23, 24, 25])
ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
ax2.axvline(BUMP_LIMIT, color=RED, linewidth=2.6, linestyle=(0, (5, 3)), zorder=2)
ax2.axvline(REACH, color=LIGHT, linewidth=2.6, zorder=2)
ax2.text(BUMP_LIMIT + 0.08, -1.78, f"reach limit {BUMP_LIMIT:.2f} mm\ndie edge to die edge\n= 25 mm bump to bump", ha="left", bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1), va="center", color=RED, fontsize=26)
ax2.text(REACH - 0.15, -0.5, "old: 25 mm", ha="right", va="center", color=MUTED, fontsize=26,
         bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1))
ax2.set_xlabel("Longest logic-to-memory link,\ndie edge to die edge (mm)\n● with area added   ○ exact size", fontsize=26)

fig.subplots_adjust(left=0.025, right=0.985, top=0.97, bottom=0.30)
# shift sketches column left of tick labels: place it via its own axes position
p = axs.get_position()
axs.set_position([0.01, p.y0, 0.045, p.height])
p1 = ax1.get_position()
ax1.set_position([0.345, p1.y0, 0.27, p1.height])
p2 = ax2.get_position()
ax2.set_position([0.655, p2.y0, 0.33, p2.height])
save(fig, "fig_chiplet", tight=False)
