"""fabric_torus.png (experiment 37, switchless fabrics): the fixed GDDR7 search leader (32 chips) with its switched
scale-up fabric beside the same chips wired directly as a 4×8 torus (a grid wrapped at its edges).

Answers Kamil's comment on slide 22 ("could we engineer different ways for the interconnect? Do we have to use these
switches?"). No ratio axis (DECK_RULES): left panel is dollars (thousand $); right panel is tokens per four-year $
as bars normalised to HGX B300 = 1, with the B300 bar drawn.
  left:  results/EXP37/analysis.json gddr7.<fabric>.hardware.parts.fabric and .four_year_usd [model]
  right: search score = gddr7.<fabric>.train.combined_score (evaluator v5.4, four-workload geometric mean) [model];
         real DeepSeek-R1 traffic = results/EXP37/hook.json switched_score (= EXP35 hook_best.gddr7.corrected) and
         corrected (torus, AISim replay) [sim].
Every plotted number is read from the files; the values quoted on the slides are asserted against them.
Run: nice -n 10 python3 -B deck_figs/fabric_torus.py (a second; reads results read-only).
"""
from fam_e_common import close, load
from style import BLUE, BLUE_L, GRID, INK, INK2, ORANGE, SURFACE, apply, plt, save

A = load("EXP37/analysis.json")["gddr7"]
H = load("EXP37/hook.json")
E35 = load("EXP35/analysis.json")["hook_best"]["gddr7"]

# --- checks against the research hand-off (PENDING_FROM_RESEARCH 2026-12-06 19:01 PT) and the slide text ----------
assert A["torus2d"]["design"]["chips"] == 32 and A["torus2d"]["hardware"]["path"]["shape"] == [4, 8]
assert H["fabric"] == "torus2d" and H["design"]["chips"] == 32
fab = {k: A[k]["hardware"]["parts"]["fabric"] for k in ("switch", "torus2d", "mesh2d", "fullmesh_groups")}
four = {k: A[k]["hardware"]["four_year_usd"] for k in fab}
score = {k: A[k]["train"]["combined_score"] for k in fab}
held = {k: A[k]["heldout"]["combined_score"] for k in fab}
close(fab["switch"], 53376, 0.5, "switch fabric $")
close(fab["torus2d"], 6144, 0.5, "torus fabric $")
close(four["switch"], 221540, 1, "switch four-year $")
close(four["torus2d"], 164248, 1, "torus four-year $")
close(score["switch"], 0.5001, 1e-4, "switch search score")
close(score["torus2d"], 0.3495, 1e-4, "torus search score")
close(score["mesh2d"], 0.3081, 1e-4, "mesh search score")
close(score["fullmesh_groups"], 0.2473, 1e-4, "groups search score")
assert held["fullmesh_groups"] == 0.0 and A["fullmesh_groups"]["heldout"]["ratio_kimi_k2_35"] == 0.0
real = {"switch": H["switched_score"], "torus2d": H["corrected"]}
close(real["switch"], 0.5818, 1e-4, "switch real traffic")
close(E35["corrected"], real["switch"], 1e-9, "EXP35 switched = hook switched_score")
close(real["torus2d"], 0.4516, 1e-4, "torus real traffic")
close(H["v53"] * H["best_factor"], real["torus2d"], 6e-5, "torus steady x factor")
print("fabric ratio", fab["switch"] / fab["torus2d"], "four-year saving", four["switch"] - four["torus2d"],
      f"({1 - four['torus2d'] / four['switch']:.1%})",
      "search kept", score["torus2d"] / score["switch"], "real kept", real["torus2d"] / real["switch"])

# --- figure ---------------------------------------------------------------------------------------------------------
SW, TO = BLUE, BLUE_L
EDGE = "#1d5fae"
apply()
fig = plt.figure(figsize=(17, 5.0))
gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.25], wspace=0.30, left=0.085, right=0.995, top=0.78, bottom=0.19)
W = 0.36

# left: thousand dollars
ax = fig.add_subplot(gs[0, 0])
for i, (vals, name) in enumerate(((fab, "Fabric parts"), (four, "Four-year cost"))):
    for dx, k, col in ((-W / 2 - 0.02, "switch", SW), (W / 2 + 0.02, "torus2d", TO)):
        v = vals[k] / 1000
        ax.bar(i + dx, v, width=W, color=col, edgecolor=EDGE, lw=2)
        ax.text(i + dx, v + 4, f"${v:.0f}k", ha="center", va="bottom", fontsize=24, color=INK)
ax.text(0, 100, f"÷{fab['switch'] / fab['torus2d']:.1f}", ha="center", va="bottom", fontsize=25, color=EDGE,
        fontweight="bold")
ax.text(1, four["switch"] / 1000 + 40, f"−{1 - four['torus2d'] / four['switch']:.0%}", ha="center", va="bottom",
        fontsize=25, color=EDGE, fontweight="bold")
ax.set_xticks([0, 1], ["Fabric parts", "Four-year cost"], fontsize=24)
ax.tick_params(axis="x", length=0)
ax.set_ylim(0, 295)
ax.set_yticks([0, 50, 100, 150, 200, 250])
ax.tick_params(axis="y", labelsize=23)
ax.set_ylabel("Thousand $", fontsize=24)
ax.grid(axis="y", color=GRID)
ax.set_xlim(-0.6, 1.6)
ax.set_title("Cost, 32-chip GDDR7 chassis [model]", fontsize=24, color=INK, pad=14)

# right: tokens per four-year $, HGX B300 = 1
ax = fig.add_subplot(gs[0, 1])
ax.bar(0, 1.0, width=0.62, color=ORANGE)
ax.text(0, 1.02, "1.00", ha="center", va="bottom", fontsize=24, color=INK)
groups = ((score, 1.75, "Search score, v5.4\n[model]"), (real, 3.75, "Four-model blend,\nR1 factor [sim]"))
for vals, c, _ in groups:
    for dx, k, col in ((-W - 0.02, "switch", SW), (W + 0.02, "torus2d", TO)):
        v = vals[k]
        ax.bar(c + dx, v, width=2 * W, color=col, edgecolor=EDGE, lw=2)
        ax.text(c + dx, v + 0.02, f"{v:.2f}", ha="center", va="bottom", fontsize=24, color=INK)
    kept = vals["torus2d"] / vals["switch"]
    ax.text(c + W + 0.02, vals["torus2d"] / 2, f"−{1 - kept:.0%}", ha="center", va="center", fontsize=23,
            color="#b23230", fontweight="bold")
ax.set_xticks([0] + [g[1] for g in groups], ["HGX B300"] + [g[2] for g in groups], fontsize=23, linespacing=1.0)
ax.tick_params(axis="x", length=0)
ax.set_ylim(0, 1.12)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0], ["0", "0.25", "0.5", "0.75", "1"], fontsize=23)
ax.set_ylabel("Tokens per four-year $\n(HGX B300 = 1)", fontsize=23, linespacing=1.0)
ax.grid(axis="y", color=GRID)
ax.set_xlim(-0.55, 4.6)
ax.set_title("Value at 35 tokens/s per user", fontsize=24, color=INK, pad=14)

# shared legend (drawn patches) across the top
from matplotlib.patches import Rectangle  # noqa: E402
for x, col, lab in ((0.22, SW, "GDDR7 chassis, switched fabric"), (0.56, TO, "same chips, torus (no switch)")):
    fig.patches.append(Rectangle((x, 0.915), 0.016, 0.056, facecolor=col, edgecolor=EDGE, lw=2,
                                 transform=fig.transFigure, figure=fig))
    fig.text(x + 0.023, 0.943, lab, fontsize=24, color=INK2, va="center")
save(fig, "fabric_torus", tight=False)
