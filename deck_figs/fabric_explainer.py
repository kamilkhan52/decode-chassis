"""fabric_explainer.png: explainer for experiment 37, why wiring the chips directly (no switch) slows the expert shuffle.

Three drawn panels of the fixed 32-chip GDDR7 search leader's scale-up fabric:
  1. switched: every chip has one link bundle to the switch, so any chip reaches any other in one hop;
  2. 4×8 torus: a grid whose edge links wrap round to the opposite edge; the cut that splits the chassis into two
     halves of 16 chips crosses 8 links (4 in the middle, 4 wrap links), and in an all-to-all expert shuffle about half
     of all traffic must cross it;
  3. fully wired groups of eight: each chip wired to the seven others of its group with one lane each (7 of its 12
     lanes); the four groups are not linked to each other (no bridges between groups in experiment 37).
Labels are read from results/EXP37/analysis.json (gddr7.<fabric>.design, .hardware.lane_peak_gbs, .hardware.path,
.hardware.chassis_collectives) [model, model/fabric.py, 383820f]. The torus shuffle limit is recomputed from the cut
(bisection x (N - 1) / (N/2)^2, uniform all-to-all) and asserted equal to the file's shuffle_bytes_s.
Run: nice -n 10 python3 -B deck_figs/fabric_explainer.py (a second; reads results read-only).
"""
import math

from matplotlib.patches import Arc, FancyBboxPatch, Rectangle

from fam_e_common import close, load
from style import BLUE, BLUE_L, INK, INK2, LIGHT, RED, SURFACE, apply, plt, save

A = load("EXP37/analysis.json")["gddr7"]
D = A["switch"]["design"]
N, LANES = D["chips"], D["serdes_lanes"]
LANE = A["switch"]["hardware"]["lane_peak_gbs"]                      # GB/s per lane per direction
T, G = A["torus2d"]["hardware"], A["fullmesh_groups"]["hardware"]
TP, TC, GP, GC = T["path"], T["chassis_collectives"], G["path"], G["chassis_collectives"]

# --- checks against the research hand-off and the slide text ---------------------------------------------------------
assert (N, LANES) == (32, 12) and TP["shape"] == [4, 8] and GP["shape"] == [4, 8]
sw_shuffle = close(LANES * LANE, 150.0, 1e-9, "switch per-chip bandwidth = 12 lanes x 12.5 GB/s")
link_t = TP["lanes_per_link"] * LANE                                  # GB/s per torus link per direction
assert TP["lanes_per_link"] == 3 and TP["max_degree"] == 4 and TP["links"] == 64
bis = close(TC["bisection_bytes_s"] / 1e9, 8 * link_t, 1e-6, "torus cut = 8 links")
half = N // 2
t_shuffle = close(TC["shuffle_bytes_s"] / 1e9, bis * (N - 1) / half ** 2, 1e-6, "torus shuffle from the cut")
close(t_shuffle, 36.3, 0.05, "torus shuffle 36.3 GB/s")
used = GP["max_degree"] * GP["lanes_per_link"]
assert used == 7 and GP["links"] == 112
g_shuffle = close(GC["shuffle_bytes_s"] / 1e9, used * LANE, 1e-6, "group shuffle = 7 lanes")
print(f"switch {sw_shuffle} GB/s, torus cut {bis} GB/s -> {t_shuffle:.2f} GB/s per chip "
      f"({sw_shuffle / t_shuffle:.2f}x), groups {used} of {LANES} lanes, {g_shuffle} GB/s within a group")

apply()
fig = plt.figure(figsize=(17, 5.2))
gs = fig.add_gridspec(1, 3, width_ratios=[1.0, 1.35, 0.95], wspace=0.10, left=0.005, right=0.995, top=0.90,
                      bottom=0.19)
CH = 0.30           # chip square size in grid units
EDGE = "#1d5fae"


def chip(ax, x, y, s=CH, fc=BLUE):
    ax.add_patch(Rectangle((x - s / 2, y - s / 2), s, s, facecolor=fc, edgecolor=EDGE, lw=1.5, zorder=3))


def frame(ax, xlim, ylim):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal")
    ax.axis("off")


def labels(ax, title, line2, line3, col3):
    """Titles and captions on fixed figure rows, centred on the panel (panels differ in aspect)."""
    box = ax.get_position()
    xc = 0.5 * (box.x0 + box.x1)
    fig.text(xc, 0.975, title, ha="center", va="top", fontsize=24, color=INK)
    fig.text(xc, 0.165, line2, ha="center", va="top", fontsize=21, color=INK2)
    fig.text(xc, 0.074, line3, ha="center", va="top", fontsize=23, color=col3, fontweight="bold")


# 1. switch -----------------------------------------------------------------------------------------------------------
ax = fig.add_subplot(gs[0, 0])
xs = [i * 0.42 for i in range(16)]
for x in xs:
    for y in (0.0, 3.0):
        ax.plot([x, x], [y, 1.5], color=INK2, lw=1.6, zorder=1)
        chip(ax, x, y)
ax.add_patch(FancyBboxPatch((xs[0] - 0.1, 1.15), xs[-1] - xs[0] + 0.2, 0.7, boxstyle="round,pad=0.02",
                            facecolor=LIGHT, edgecolor=INK2, lw=2, zorder=2))
ax.text((xs[0] + xs[-1]) / 2, 1.5, "switch", ha="center", va="center", fontsize=23, color=INK, zorder=4)
frame(ax, (-0.4, xs[-1] + 0.4), (-0.6, 3.6))
labels(ax, "Switch", "any chip to any chip in one hop",
       f"shuffle {sw_shuffle:.0f} GB/s per chip", EDGE)

# 2. 4x8 torus --------------------------------------------------------------------------------------------------------
ax = fig.add_subplot(gs[0, 1])
R, C = TP["shape"]
mid = C / 2 - 0.5                      # cut between columns 3 and 4
for r in range(R):
    for c in range(C):
        if c < C - 1:                  # row links; the middle one crosses the cut
            red = c == C // 2 - 1
            ax.plot([c, c + 1], [r, r], color=RED if red else INK2, lw=4 if red else 2, zorder=1)
        if r < R - 1:
            ax.plot([c, c], [r, r + 1], color=INK2, lw=2, zorder=1)
        chip(ax, c, r)
    # row wrap link (left edge to right edge): drawn as stubs leaving both edges; it also crosses the cut
    for x0, x1 in ((0, -0.55), (C - 1, C - 0.45)):
        ax.plot([x0, x1], [r, r], color=RED, lw=4, zorder=1)
        ax.plot([x1], [r], marker="o", ms=8, mfc=SURFACE, mec=RED, mew=2.5, zorder=2)
for c in range(C):                     # column wrap links (top to bottom)
    for y0, y1 in ((0, -0.5), (R - 1, R - 0.5)):
        ax.plot([c, c], [y0, y1], color=INK2, lw=2, zorder=1)
        ax.plot([c], [y1], marker="o", ms=7, mfc=SURFACE, mec=INK2, mew=2, zorder=2)
ax.plot([mid, mid], [-0.75, R - 0.25], color=RED, lw=3, ls=(0, (4, 3)), zorder=4)
ax.text(mid, R - 0.15, "cut", ha="center", va="bottom", fontsize=22, color=RED, fontweight="bold")
ax.text(-0.55, R - 0.15, "16 chips", ha="left", va="bottom", fontsize=21, color=INK2)
ax.text(C - 0.45, R - 0.15, "16 chips", ha="right", va="bottom", fontsize=21, color=INK2)
ax.plot([0.75], [-1.13], marker="o", ms=9, mfc=SURFACE, mec=INK2, mew=2.5, clip_on=False)
ax.text(1.0, -1.13, "link wraps round to the opposite edge", ha="left", va="center", fontsize=20, color=INK2)
frame(ax, (-0.85, C - 0.15), (-1.45, R + 0.35))
labels(ax, "Grid wrapped at its edges (4×8 torus)",
       f"4 middle + 4 wrap links (red) cross the cut: {bis:.0f} GB/s",
       f"shuffle {t_shuffle:.1f} GB/s per chip", RED)

# 3. fully wired groups of eight ----------------------------------------------------------------------------------------
ax = fig.add_subplot(gs[0, 2])
k = GP["shape"][1]
pts = [(1.45 * math.cos(2 * math.pi * i / k + math.pi / 8), 1.45 * math.sin(2 * math.pi * i / k + math.pi / 8))
       for i in range(k)]
for i in range(k):
    for j in range(i + 1, k):
        ax.plot([pts[i][0], pts[j][0]], [pts[i][1], pts[j][1]], color=INK2, lw=1.6, zorder=1)
for x, y in pts:
    chip(ax, x, y, s=0.42)
ax.text(2.05, 0, f"× {GP['shape'][0]}", ha="left", va="center", fontsize=24, color=INK)
ax.text(2.05, -0.55, "groups,\nnot linked", ha="left", va="top", fontsize=20, color=INK2, linespacing=1.0)
frame(ax, (-1.9, 3.6), (-1.95, 1.95))
labels(ax, "Fully wired groups of eight", f"{used} of {LANES} lanes per chip used",
       f"shuffle {g_shuffle:.1f} GB/s, within 8 chips", INK2)

save(fig, "fabric_explainer", tight=False)
