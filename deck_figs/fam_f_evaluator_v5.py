"""fig_evaluator_v5.png (EXP29): custom memory against the GDDR7 leader once the package review's corrections are
scoring rules (evaluator v5).

Left: chassis ÷ HGX B300 decode tokens per four-year $ [model]. Rows: the search's earlier best custom design scored
by the old rules (results/EXP29/analysis.json -> archive_rows[family custom_dram:standard, 48 x 13].v42; now
infeasible, v5 = 0), the best custom design under the corrected rules (best_custom_v5: score, heldout_workloads, nre
mid $330M at 5,000 chassis), and the GDDR7 leader (gddr7_leader: score, nre mid $200M at 5,000 chassis). Lines: the
preregistered bar to call custom memory the lead (1.10 x the GDDR7 leader) and parity.
Right: price-basis sensitivity (review correction C7; not scored): best_custom_v5.c7.custom_priced_from_gddr7_basis
and gddr7_leader.c7.gddr7_priced_on_ddr5_area_basis.
Every plotted number is read from the file; the numbers the research hand-off quotes are asserted against it.
"""
from fam_e_common import close, load
from matplotlib.ticker import FuncFormatter
from style import (BLUE, BLUE_L, GRID, INK, INK2, MUTED, ORANGE, ORANGE_L, RED, SURFACE, apply, plt, save)

apply()
a = load("EXP29/analysis.json")
b, g = a["best_custom_v5"], a["gddr7_leader"]
old = next(r for r in a["archive_rows"]
           if r["family"] == "custom_dram:standard" and r["units_per_chip"] == 48 and r["chips"] == 13)
old_s = close(old["v42"], 0.739, 0.0006, "archived survivor, old rules")
close(old["v5"], 0.0, 0, "archived survivor, corrected rules")
cs = close(b["score"]["combined_score"], 0.593, 0.0006, "best custom v5")
ch = close(b["heldout_workloads"], 0.544, 0.0006, "best custom held out")
cn = close(b["nre"]["NRE mid $330M"]["5,000 boxes"], 0.501, 0.0006, "best custom, mid design cost")
gs = close(g["score"]["combined_score"], 0.559, 0.0006, "GDDR7 leader")
gn = close(g["nre"]["NRE mid $200M"]["5,000 boxes"], 0.474, 0.0006, "GDDR7, mid design cost")
c7c = close(b["c7"]["custom_priced_from_gddr7_basis"]["combined_score"], 0.758, 0.0006, "custom on GDDR7 $/GB")
c7g = close(g["c7"]["gddr7_priced_on_ddr5_area_basis"]["combined_score"], 0.443, 0.0006, "GDDR7 on DDR5 area")
bar = close(1.10 * gs, 0.615, 0.0006, "1.10x bar")
close(a["stretch_32gts_best"]["score"], 0.588, 0.0006, "32 GT/s stretch best")
d, gd = b["design"], g["design"]
assert (d["units_per_chip"], d["chips"], d["device"]["link_rate_gts"]) == (36, 20, 16)
assert a["ruling"] == "kept as a seed, not separated from GDDR7"

fig = plt.figure(figsize=(17, 5.3))
gsp = fig.add_gridspec(1, 2, width_ratios=[2.35, 1], wspace=0.06)
ax, axc = fig.add_subplot(gsp[0]), fig.add_subplot(gsp[1])
fmt = FuncFormatter(lambda v, _: f"{v:.1f}×")
MS = 19

# ---- left: where each design scores ----
rows = [(f"Earlier best custom\n({old['units_per_chip']} dies × {old['chips']} chips)", 0),
        (f"Best custom, corrected\n({d['units_per_chip']} dies × {d['chips']} chips, "
         f"{d['device']['link_rate_gts']} GT/s)", 1),
        (f"GDDR7 leader\n({gd['units_per_chip']} devices × {gd['chips']} chips)", 2)]
# row 0: old score, now infeasible
ax.plot(old_s, 0, "o", ms=MS, mfc=SURFACE, mec=MUTED, mew=3.5, zorder=3)
ax.plot(old_s, 0, "x", ms=MS - 4, color=RED, mew=4, zorder=4)
ax.text(old_s + 0.018, 0, f"{old_s:.3f}× by the old rules:\nnow fails reach and die size", ha="left", va="center",
        color=INK2, fontsize=26)
# rows 1-2: score, design cost (and held-out for custom)
for y, s, n, col, light in ((1, cs, cn, BLUE, BLUE_L), (2, gs, gn, ORANGE, ORANGE_L)):
    ax.plot([n, s], [y, y], color=light, lw=12, solid_capstyle="round", zorder=1)
    ax.plot(n, y, "s", ms=MS - 2, mfc=SURFACE, mec=col, mew=3.5, zorder=3)
    ax.plot(s, y, "o", ms=MS, color=col, zorder=4)
    ax.text(s, y - 0.30, f"{s:.3f}×", ha="center", va="bottom", color=col, fontsize=26, fontweight="bold")
    ax.text(n, y + 0.30, f"{n:.3f}×", ha="center", va="top", color=col, fontsize=26)
ax.plot(ch, 1, "D", ms=MS - 5, mfc=SURFACE, mec=BLUE, mew=3, zorder=3)
ax.text(ch, 1 + 0.30, f"{ch:.3f}×", ha="center", va="top", color=BLUE, fontsize=26)
# thresholds
ax.axvline(bar, color=RED, lw=2.6, ls=(0, (5, 3)), zorder=2)
ax.text(bar + 0.008, 1.55, f"needed to lead:\n1.10 × GDDR7 = {bar:.3f}×", ha="left", va="center", color=RED,
        fontsize=26, bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1))
ax.axvline(1.0, color=INK2, lw=2.6, zorder=2)
ax.text(0.99, 2.3, "parity", ha="right", va="center", color=INK2, fontsize=26)
ax.set_yticks([r[1] for r in rows], [r[0] for r in rows])
ax.tick_params(axis="y", length=0, pad=10, labelsize=26, labelcolor=INK)
ax.set_ylim(2.55, -0.55)
ax.set_xlim(0.44, 1.02)
ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
ax.xaxis.set_major_formatter(fmt)
ax.grid(axis="x", color=GRID)
ax.spines["left"].set_visible(False)
ax.set_xlabel("Chassis ÷ HGX B300, tokens per four-year $\n"
              "●  score    ◇  held-out workloads    □  with mid design cost, 5,000 chassis", fontsize=26)

# ---- right: price basis ----
for y, s, c7, col, lab in ((0, cs, c7c, BLUE, "custom priced\nlike GDDR7 per GB"),
                           (1, gs, c7g, ORANGE, "GDDR7 priced\nby DDR5 area")):
    axc.annotate("", xy=(c7, y), xytext=(s, y),
                 arrowprops=dict(arrowstyle="-|>", color=col, lw=3.5, mutation_scale=30, shrinkA=13, shrinkB=2))
    axc.plot(s, y, "o", ms=MS, color=col, zorder=4)
    axc.text(c7, y + 0.24, f"{c7:.3f}×", ha="center", va="top", color=col, fontsize=26, fontweight="bold")
    axc.text((s + c7) / 2, y - 0.22, lab, ha="center", va="bottom", color=INK2, fontsize=26)
axc.set_ylim(1.55, -0.95)
axc.set_yticks([])
axc.set_xlim(0.40, 0.82)
axc.set_xticks([0.4, 0.5, 0.6, 0.7, 0.8])
axc.xaxis.set_major_formatter(fmt)
axc.grid(axis="x", color=GRID)
axc.spines["left"].set_visible(False)
axc.set_xlabel("Same ratio, other price basis\n(dot: as scored; arrow: other basis)", fontsize=26)

fig.subplots_adjust(left=0.215, right=0.99, top=0.97, bottom=0.25)
save(fig, "fig_evaluator_v5", tight=False)
