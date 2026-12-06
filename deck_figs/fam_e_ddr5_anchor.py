"""fig_ddr5_anchor.png (EXP24): our Ramulator DDR5 replay vs public hardware measurements (8 x DDR5-6400 channels).

Left: bandwidth in GB/s measured on AMD EPYC 9575F (Boston Limited, public) vs our frozen Ramulator replay, for the
read-only stream, two reads per streaming write (MLC Triad-like, non-temporal stores) and STREAM Triad scored
against the write-allocating replay. Right: replay error vs measurement for EPYC and Xeon 6761P with the 15 % rule.
Data: results/EXP24/analysis.json -> comparisons[] (host, benchmark, store_policy, measured_gb_s, simulated_gb_s,
relative_error), anchor.error_limit, anchor.channels, anchor.rate_mt_s.
"""
from fam_e_common import close, load
from style import BLUE, GRID, INK, INK2, LIGHT, MUTED, RED, SURFACE, apply, plt, save
from matplotlib.ticker import FuncFormatter

apply()
d = load("EXP24/analysis.json")
A = d["anchor"]
assert (A["channels"], A["rate_mt_s"]) == (8, 6400)
LIMIT = close(A["error_limit"], 0.15, 1e-9, "error limit")
CASES = [("MLC all reads", "read", "Read only"),
         ("MLC Triad-like", "non_temporal", "Two reads per streaming write"),
         ("STREAM Triad", "write_allocate", "STREAM Triad vs write-allocating replay")]
rows = {(r["host"], r["benchmark"], r["store_policy"]): r for r in d["comparisons"]}
EXP = {"EPYC 9575F": [(383.7, 377.4, -0.016), (331.7, 280.9, -0.153), (332.3, 247.8, -0.254)],
       "Xeon 6761P": [(383.2, 377.4, -0.015), (328.0, 280.9, -0.144), (326.7, 247.8, -0.242)]}
for host, exp in EXP.items():
    for (b, p, _), (m, s, e) in zip(CASES, exp):
        r = rows[(host, b, p)]
        close(r["measured_gb_s"], m, 0.05, f"{host} {b} measured")
        close(r["simulated_gb_s"], s, 0.06, f"{host} {b} replay")
        close(r["relative_error"], e, 0.0006, f"{host} {b} error")
        close(r["relative_error"], r["simulated_gb_s"] / r["measured_gb_s"] - 1, 1e-6, "error definition")

fig, (ax, ax2) = plt.subplots(1, 2, figsize=(17, 6.0), gridspec_kw={"width_ratios": [1.55, 1]})
H, STEP = 0.36, 1.55
YMAX = 2 * STEP + 0.4 + 2 * H + 0.2
for i, (b, p, label) in enumerate(CASES):
    r = rows[("EPYC 9575F", b, p)]
    y0 = i * STEP
    ax.text(0, y0, label, ha="left", va="center", fontsize=26, color=INK)
    for j, (key, color, name) in enumerate((("measured_gb_s", INK2, "measured on EPYC"),
                                             ("simulated_gb_s", BLUE, "our replay"))):
        v = r[key]
        yb = y0 + 0.42 + j * (H + 0.03)
        ax.barh(yb, v, height=H, color=color)
        ax.text(v + 6, yb, f"{v:.1f}", va="center", ha="left", fontsize=25, color=INK)
        if i == 0:
            ax.text(8, yb, name, va="center", ha="left", fontsize=24, color="white", fontweight="bold")
ax.set_ylim(YMAX, -0.35)
ax.set_yticks([])
ax.set_xlim(0, 450)
ax.set_xticks([0, 100, 200, 300, 400])
ax.set_xlabel("Bandwidth (GB/s), 8 channels of DDR5-6400", fontsize=26)
ax.spines["left"].set_visible(False)
ax.grid(axis="x", color=GRID)

# right: errors for both hosts, aligned with the bar pairs
ax2.axvline(-LIMIT * 100, color=RED, linewidth=2.6, linestyle=(0, (5, 3)))
ax2.axvline(0, color=INK2, linewidth=2.6)
ax2.text(-LIMIT * 100 + 0.6, 0, f"{LIMIT * 100:.0f}% rule", color=RED, fontsize=25, ha="left", va="center")
ax2.text(-35, 0, "● EPYC   ■ Xeon", color=INK2, fontsize=25, ha="left", va="center")
for i, (b, p, label) in enumerate(CASES):
    yc = i * STEP + 0.42 + (H + 0.03) / 2
    for host, mk, dy in (("EPYC 9575F", "o", -0.2), ("Xeon 6761P", "s", 0.2)):
        e = rows[(host, b, p)]["relative_error"] * 100
        fails = abs(e) > LIMIT * 100
        ax2.plot(e, yc + dy, mk, markersize=19, markerfacecolor=BLUE if not fails else RED,
                 markeredgecolor="white", markeredgewidth=2)
        ax2.text(e - 1.2, yc + dy, f"{e:.1f}%", ha="right", va="center", fontsize=24,
                 color=INK if not fails else RED)
ax2.set_ylim(YMAX, -0.35)
ax2.set_yticks([])
ax2.set_xlim(-36, 2)
ax2.set_xticks([-30, -20, -10, 0])
ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}%"))
ax2.spines["left"].set_visible(False)
ax2.grid(axis="x", color=GRID)
ax2.set_xlabel("Replay error vs measured", fontsize=26)
fig.subplots_adjust(left=0.02, right=0.985, bottom=0.17, top=0.95, wspace=0.08)
save(fig, "fig_ddr5_anchor", tight=False)
