"""fig_serving_check.png (EXP31): the search's three seed designs before and after charging the slowest attention group.

Rows (results/EXP31/analysis.json -> rows[<design>]): evaluator v5.1 score ("score", chassis ÷ HGX B300 tokens per
four-year $, four-workload geometric mean, reference setting) and the serving-corrected score ("corrected" = score ×
"factor"; factor = geometric mean of the two slowest-arm trace adjustments on DeepSeek-R1 Mooncake traces, AISim with
the chassis_table provider, B300 side as archived in EXP13). Annotated: attention groups and sequences per group
(rows[..].groups, layout.seqs_per_group). Ratio 2x2 ÷ GDDR7 corrected and the preregistered ruling are read from the
file. Every plotted number is read from the file; numbers quoted in the deck are asserted against it.
"""
from fam_e_common import close, load
from matplotlib.ticker import FuncFormatter
from style import BLUE, GRID, INK, INK2, RED, SURFACE, VIOLET, apply, plt, save

a = load("EXP31/analysis.json")
R = a["rows"]
assert a["regression"]["passed"] and a["needs_imbalance_term"]
close(R["custom_2x2_48x16"]["score"], 0.645, 0.0006, "2x2 score")
close(R["custom_2x2_48x16"]["corrected"], 0.322, 0.0006, "2x2 corrected")
close(R["custom_1die_36x20"]["corrected"], 0.402, 0.0006, "one die corrected")
close(R["gddr7_leader"]["corrected"], 0.361, 0.0006, "GDDR7 corrected")
close(a["ratio_2x2_over_gddr7_corrected"], 0.892, 0.0006, "2x2 / GDDR7 corrected")
assert a["ruling"] == "GDDR7 leads G5"

rows = [("custom_2x2_48x16", "Custom memory, 2×2 split logic\n48 dies × 16 chips", VIOLET),
        ("custom_1die_36x20", "Custom memory, one logic die\n36 dies × 20 chips", VIOLET),
        ("gddr7_leader", "GDDR7 leader\n16 devices × 32 chips", BLUE)]

apply()
fig, ax = plt.subplots(figsize=(17, 6.0))
LAB = dict(fontsize=26, bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1))
for y, (key, name, col) in enumerate(rows):
    r = R[key]
    s, c, f = r["score"], r["corrected"], r["factor"]
    ax.annotate("", xy=(c, y), xytext=(s, y),
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=3.5, mutation_scale=30, shrinkA=14, shrinkB=12))
    ax.plot(s, y, "o", ms=20, mfc=SURFACE, mec=col, mew=3.5, zorder=4)
    ax.plot(c, y, "o", ms=20, color=col, zorder=4)
    ax.text(s + 0.012, y, f"{s:.3f}×", ha="left", va="center", color=INK2, **LAB)
    ax.text(c - 0.012, y, f"{c:.3f}×", ha="right", va="center", color=col, fontweight="bold", **LAB)
    ax.text((s + c) / 2, y - 0.3, f"× {f:.2f}", ha="center", va="bottom", color=RED, **LAB)
    ax.text(0.745, y, f"{name}\n{r['groups']} attention groups of ~{r['layout']['seqs_per_group']:.0f}",
            ha="left", va="center", color=col, linespacing=1.05, **LAB)
ax.set_yticks([])
ax.set_ylim(2.6, -0.75)
ax.set_xlim(0.2, 1.08)
ax.set_xticks([0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}×"))
ax.spines["bottom"].set_bounds(0.2, 0.7)
ax.grid(axis="x", color=GRID)
ax.spines["left"].set_visible(False)
ax.set_xlabel("Chassis ÷ HGX B300, tokens per four-year $ (search score)\n"
              "○ evaluator score    ● with the slowest attention group charged", fontsize=26, x=0.32)
save(fig, "fig_serving_check")
