"""fig_serving_check.png (EXP31): the search's three seed designs on real DeepSeek-R1 traffic, busiest attention group charged.

Per design (results/EXP31/analysis.json -> rows[<design>]; results/EXP31/layouts.json -> [<design>]):
  hollow  = evaluator v5.1 score (chassis ÷ HGX B300 tokens per four-year $, four-workload mean, reference setting);
  red     = preregistered correction at the evaluator's own layout ("corrected" = score × "factor");
  filled  = post-hoc best layout with the busiest group charged ("corrected_best_layout", layout "best_layout").
Factor = geometric mean of the slowest-arm trace adjustments on the Mooncake conv and tool traces [sim, AISim + our
chassis_table provider, grouped attention; B300 cells from EXP13's archive]. Every plotted number is read from the files;
the numbers quoted in the deck are asserted against them.
"""
from fam_e_common import close, load
from matplotlib.ticker import FuncFormatter
from style import BLUE, GRID, INK, INK2, RED, SURFACE, VIOLET, apply, plt, save

a = load("EXP31/analysis.json")
L = load("EXP31/layouts.json")
R = a["rows"]
assert a["regression"]["passed"] and a["needs_imbalance_term"] and a["ruling"] == "GDDR7 leads G5"
close(R["custom_2x2_48x16"]["corrected"], 0.322, 0.0006, "2x2 corrected")
close(R["custom_1die_36x20"]["corrected"], 0.402, 0.0006, "one die corrected")
close(R["gddr7_leader"]["corrected"], 0.361, 0.0006, "GDDR7 corrected")
close(a["ratio_2x2_over_gddr7_corrected"], 0.892, 0.0006, "2x2 / GDDR7 corrected")
close(L["custom_2x2_48x16"]["corrected_best_layout"], 0.571, 0.0006, "2x2 best layout")
close(L["custom_1die_36x20"]["corrected_best_layout"], 0.530, 0.0006, "one die best layout")
close(L["gddr7_leader"]["corrected_best_layout"], 0.582, 0.0006, "GDDR7 best layout")
close(L["ratio_2x2_over_gddr7_best_layout"], 0.982, 0.0006, "2x2 / GDDR7 best layout")


def best_row(key):
    d = L[key]
    return next(r for r in d["rows"] if r["layout"] == d["best_layout"])


def groups_text(key):
    r, b = R[key], best_row(key)
    own = f"{r['groups']} groups of ~{r['layout']['seqs_per_group']:.0f}"
    if b["grouped"]:
        width, per_group = int(b["layout"].split("_")[0][1:]), int(b["layout"].split("_dp")[-1])  # w<chips>_..._dp<chips per group>
        best = f"{width // per_group} groups of ~{b['seqs_per_group']:.0f}"
    else:   # e.g. w8_ep1_tp8: replicas of 8 chips with tensor-parallel attention (no groups, no skew)
        best = f"replicas of {int(b['layout'].split('_')[0][1:])}, attention split"
    best += f" ({b['steady_rel'] * 100:.0f} % rate)"
    return own, best


rows = [("custom_2x2_48x16", "Custom memory, 2×2 split logic", VIOLET),
        ("custom_1die_36x20", "Custom memory, one logic die", VIOLET),
        ("gddr7_leader", "GDDR7 leader", BLUE)]

apply()
fig, ax = plt.subplots(figsize=(17, 6.6))
LAB = dict(fontsize=25, bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1))
for y, (key, name, col) in enumerate(rows):
    r = R[key]
    s, c, cb = r["score"], r["corrected"], L[key]["corrected_best_layout"]
    ax.plot([c, s], [y, y], color=col, lw=2, alpha=0.35, zorder=1)
    ax.annotate("", xy=(c, y), xytext=(s, y),
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=3, mutation_scale=26, shrinkA=13, shrinkB=11))
    ax.plot(s, y, "o", ms=19, mfc=SURFACE, mec=col, mew=3.5, zorder=4)
    ax.plot(c, y, "o", ms=17, color=RED, zorder=4)
    ax.plot(cb, y + 0.32, "D", ms=17, color=col, zorder=5)
    ax.plot([cb, cb], [y + 0.05, y + 0.32], color=col, lw=1.5, ls=(0, (2, 2)), zorder=2)
    ax.text(s + 0.012, y, f"{s:.2f}×", ha="left", va="center", color=INK2, **LAB)
    ax.text(c - 0.012, y, f"{c:.2f}×", ha="right", va="center", color=RED, **LAB)
    ax.text(cb + 0.012, y + 0.32, f"{cb:.2f}×", ha="left", va="center", color=col, fontweight="bold", **LAB)
    own, best = groups_text(key)
    ax.text(0.715, y + 0.12, f"{name}\nown layout: {own}\nbest: {best}", ha="left", va="center", color=col,
            linespacing=1.05, **LAB)
ax.set_yticks([])
ax.set_ylim(2.75, -0.55)
ax.set_xlim(0.25, 1.12)
ax.set_xticks([0.3, 0.4, 0.5, 0.6, 0.7])
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}×"))
ax.spines["bottom"].set_bounds(0.25, 0.7)
ax.grid(axis="x", color=GRID)
ax.spines["left"].set_visible(False)
ax.set_xlabel("Chassis ÷ HGX B300, tokens per four-year $ (search score)", fontsize=25, loc="left")
fig.text(0.012, 0.012, "○ evaluator score    ● busiest attention group charged, evaluator’s layout (preregistered)\n"
         "◆ busiest attention group charged, best layout (post hoc)", ha="left", va="bottom", fontsize=25,
         color=INK2, linespacing=1.1)
fig.subplots_adjust(left=0.02, right=0.99, top=0.97, bottom=0.30)
save(fig, "fig_serving_check", tight=False)
