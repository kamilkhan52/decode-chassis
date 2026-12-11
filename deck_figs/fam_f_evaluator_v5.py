"""fig_evaluator_v5.png (EXP29): custom memory against the GDDR7 leader once the package review's corrections are
scoring rules (evaluator v5).

Left: chassis ÷ HGX B300 decode tokens per four-year $ [model]. Rows: the search's earlier best custom design scored
by the old rules (results/EXP29/analysis.json -> archive_rows[family custom_dram:standard, 48 x 13].v42; now
infeasible, v5 = 0), the best custom design under the corrected rules (best_custom_v5: score, heldout_workloads, nre
mid $330M at 5,000 chassis), and the GDDR7 leader (gddr7_leader: score, nre mid $200M at 5,000 chassis). Lines: the
preregistered bar to call custom memory the lead (1.10 x the GDDR7 leader) and parity.
Right: price-basis sensitivity (review correction C7; not scored): best_custom_v5.c7.custom_priced_from_gddr7_basis
and gddr7_leader.c7.gddr7_priced_on_ddr5_area_basis.
EXP30 (evaluator v5.1, logic may be split into chiplets): results/EXP30/analysis.json -> best_by_split["2x2"]
(score, nre mid $330M at 5,000 chassis) and best_by_split["1x1"] (must equal the EXP29 one-die design).
The price-basis panel is EXP29 only (one-die custom design; EXP30 has no price-basis run).
Every plotted number is read from the file; the numbers the research hand-off quotes are asserted against it.
"""
from fam_e_common import close, load
from matplotlib.ticker import FuncFormatter
from style import (BLUE, BLUE_L, GRID, INK, INK2, MUTED, RED, SURFACE, VIOLET, apply, plt, save)

VIOLET_L = "#ddd8f6"   # light search violet (custom memory is a search-track design; GDDR7 chassis stays chassis blue)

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
e30 = load("EXP30/analysis.json")
sp = e30["best_by_split"]["2x2"]
close(e30["best_by_split"]["1x1"]["score"]["combined_score"], cs, 0, "EXP30 one die = EXP29 best")
ss = close(sp["score"]["combined_score"], 0.645, 0.0006, "2x2 split best")
sn = close(sp["nre"]["NRE mid $330M"]["5,000 boxes"], 0.544, 0.0006, "2x2 split, mid design cost")
close(sp["heldout_workloads"], 0.594, 0.0006, "2x2 held out")
spt = sp["point"]
assert (spt["units"], spt["chips"], spt["rate"]) == (48, 16, 16) and sp["score"]["feasible_unfavourable"]
close(a["stretch_32gts_best"]["score"], 0.588, 0.0006, "32 GT/s stretch best")
d, gd = b["design"], g["design"]
assert (d["units_per_chip"], d["chips"], d["device"]["link_rate_gts"]) == (36, 20, 16)
assert a["ruling"] == "kept as a seed, not separated from GDDR7"

fig = plt.figure(figsize=(17, 5.8))
gsp = fig.add_gridspec(1, 2, width_ratios=[2.2, 1], wspace=0.10)
ax, axc = fig.add_subplot(gsp[0]), fig.add_subplot(gsp[1])
fmt = FuncFormatter(lambda v, _: f"{v:.1f}×")
MS = 19
LAB = dict(fontsize=26, bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1))

# ---- left: where each design scores (held-out values are quoted on the slide, not drawn) ----
ax.plot(old_s, 0, "o", ms=MS, mfc=SURFACE, mec=MUTED, mew=3.5, zorder=3)
ax.plot(old_s, 0, "x", ms=MS - 4, color=RED, mew=4, zorder=4)
ax.text(old_s + 0.02, 0, f"Earlier best custom,\n{old['units_per_chip']} dies × {old['chips']} chips: "
        f"{old_s:.3f}×\nnow fails reach, die size", ha="left", va="center", color=INK2, zorder=5, **LAB)
rows = [(1, cs, cn, VIOLET, VIOLET_L, f"Custom, one logic die\n{d['units_per_chip']} dies × {d['chips']} chips"),
        (2, ss, sn, VIOLET, VIOLET_L, f"Custom, logic in 2×2 chiplets\n{spt['units']} dies × {spt['chips']} chips"),
        (3, gs, gn, BLUE, BLUE_L, f"GDDR7 leader\n{gd['units_per_chip']} channels × {gd['chips']} chips")]
for y, s_, n, col, light, name in rows:
    ax.plot([n, s_], [y, y], color=light, lw=12, solid_capstyle="round", zorder=1)
    ax.plot(n, y, "s", ms=MS - 2, mfc=SURFACE, mec=col, mew=3.5, zorder=3)
    ax.plot(s_, y, "o", ms=MS, color=col, zorder=4)
    ax.text(s_ + 0.012, y + 0.2, f"{s_:.3f}×", ha="right", va="top", color=col, fontsize=26, fontweight="bold",
            zorder=5, bbox=dict(facecolor=SURFACE, edgecolor="none", pad=0.5))
    ax.text(n, y + 0.2, f"{n:.3f}×", ha="center", va="top", color=col, fontsize=26)
    ax.text(0.685, y, name, ha="left", va="center", color=col, **LAB)
ax.axvline(bar, color=RED, lw=2.6, ls=(0, (5, 3)), zorder=2)
ax.text(bar - 0.008, 0, f"needed to lead:\n1.10 × GDDR7\n= {bar:.3f}×", ha="right", va="center", color=RED, **LAB)
ax.axvline(1.0, color=INK2, lw=2.6, zorder=2)
ax.text(0.993, 3.35, "parity", ha="right", va="center", color=INK2, **LAB)
ax.set_yticks([])
ax.set_ylim(3.6, -0.62)
ax.set_xlim(0.44, 1.03)
ax.set_xticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
ax.xaxis.set_major_formatter(fmt)
ax.grid(axis="x", color=GRID)
ax.spines["left"].set_visible(False)
ax.set_xlabel("Chassis ÷ HGX B300, tokens per four-year $\n"
              "●  as scored     □  with mid design cost, 5,000 chassis", fontsize=26)

# ---- right: price basis (sensitivity, not scored) ----
for y, s, c7, col, lab in ((0, cs, c7c, VIOLET, "One-die custom priced\nlike GDDR7 per GB"),
                           (1.6, gs, c7g, BLUE, "GDDR7 priced\nby DDR5 die area")):
    axc.annotate("", xy=(c7, y), xytext=(s, y),
                 arrowprops=dict(arrowstyle="-|>", color=col, lw=3.5, mutation_scale=30, shrinkA=13, shrinkB=2))
    axc.plot(s, y, "o", ms=MS, color=col, zorder=4)
    axc.text(c7, y + 0.18, f"{c7:.3f}×", ha="center", va="top", color=col, fontsize=26, fontweight="bold")
    axc.text(0.405, y - 0.2, lab, ha="left", va="bottom", color=INK2, fontsize=26)
axc.set_ylim(2.3, -0.95)
axc.set_yticks([])
axc.set_xlim(0.40, 0.84)
axc.set_xticks([0.5, 0.6, 0.7, 0.8])
axc.xaxis.set_major_formatter(fmt)
axc.grid(axis="x", color=GRID)
axc.spines["left"].set_visible(False)
axc.set_xlabel("Same ratio under the\nother memory price basis", fontsize=26)

fig.subplots_adjust(left=0.01, right=0.99, top=0.97, bottom=0.225)
save(fig, "fig_evaluator_v5", tight=False)
