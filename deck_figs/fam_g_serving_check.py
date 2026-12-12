"""fig_serving_check.png (EXP33 + EXP34; EXP31 kept in the speaker notes): the search's leading design per memory family,
steady state against real DeepSeek-R1 traffic, as bars of tokens per four-year $ normalised to HGX B300 = 1.

No ratio axis (DECK_RULES, Kamil 6 Dec): the search score is by construction chassis ÷ HGX B300 tokens per four-year $
(the result files hold no absolute tokens per four-year $ for either side), so each bar is one quantity normalised to
the B300, and the B300 bar (= 1 by definition) is drawn.
  solid bars   = evaluator v5.3 steady-state score (results/EXP33/hook.json -> [<design>]["score"], = analysis.json
                 "v5.3" best_by_split) [model];
  hatched bars = score with the busiest attention group charged on Mooncake chat + tool traces, each design at its best
                 layout (results/EXP33/hook.json -> [<design>]["corrected_best_layout"]) [sim, AISim + chassis_table].
Every plotted number is read from the files; the numbers quoted in the deck are asserted against them.
"""
from fam_e_common import close, load
from matplotlib.patches import Rectangle
from style import BLUE, GRID, INK, INK2, ORANGE, SURFACE, VIOLET, apply, plt, save

H = load("EXP33/hook.json")
A = load("EXP33/analysis.json")
V = load("EXP34/v54_seeds.json")["rows"]
E34 = load("EXP34/analysis.json")
R31, L31 = load("EXP31/analysis.json")["rows"], load("EXP31/layouts.json")

# --- checks against the hand-off (PENDING_FROM_RESEARCH 2026-12-06 17:36 PT) and the deck text -------------------
assert A["ruling"] == "custom family not separated from GDDR7"
best = A["v5.3"]["best_by_split"]
close(best["1x2"]["score"]["combined_score"], 0.6115, 1e-4, "1x2 steady")
close(best["2x2"]["score"]["combined_score"], 0.6081, 1e-4, "2x2 steady")
close(best["1x1"]["score"]["combined_score"], 0.5631, 1e-4, "one die steady")
assert (best["1x2"]["point"]["units"], best["1x2"]["point"]["chips"]) == (40, 16)
assert (best["1x1"]["point"]["units"], best["1x1"]["point"]["chips"]) == (32, 20)
close(H["custom_1x2_40x16"]["score"], 0.6115, 1e-4, "hook 1x2 score")
close(H["custom_1x2_40x16"]["corrected_best_layout"], 0.475, 6e-4, "1x2 real traffic")
close(H["custom_1die_32x20"]["corrected_best_layout"], 0.462, 6e-4, "one die real traffic")
close(H["gddr7_leader"]["score"], 0.5591, 1e-4, "GDDR7 steady")
close(H["gddr7_leader"]["corrected_best_layout"], 0.582, 6e-4, "GDDR7 real traffic")
close(H["ratios_to_gddr7_best_layout"]["custom_1x2_40x16"], 0.82, 0.005, "1x2 / GDDR7 real traffic")
assert H["gddr7_leader"]["best_layout"] == "w8_ep1_tp8" and H["custom_1x2_40x16"]["best_layout"] == "w16_ep16_dp4"
# EXP34: form 3 (floor 20) 16/16 within ±20 %; v5.4 ranks custom 1x2 at ~1.05x GDDR7
f3 = E34["form3_all"]
assert f3["points_within_20"] == 16 and f3["n"] == 16 and E34["floor"] == 20.0
v54_ratio = V["custom_1x2_40x16"]["v5.4"]["score"] / V["gddr7_leader"]["v5.4"]["score"]
close(v54_ratio, 1.05, 0.006, "v5.4 custom / GDDR7")
# EXP31 values quoted in the speaker notes
for k, s, c in (("custom_2x2_48x16", 0.645, 0.571), ("custom_1die_36x20", 0.593, 0.530), ("gddr7_leader", 0.559, 0.582)):
    close(R31[k]["score"], s, 6e-4, f"EXP31 {k} score")
    close(L31[k]["corrected_best_layout"], c, 6e-4, f"EXP31 {k} best layout")

# --- figure ---------------------------------------------------------------------------------------------------------
VIOLET_L = "#9a8fe3"
B300_C = ORANGE   # house colour for the GPU baseline (style.py; slides 8, 9, 17, 22)
fams = [("custom_1x2_40x16", "Custom memory, 1×2 split\n40 dies × 16 chips", VIOLET),
        ("custom_1die_32x20", "Custom memory, one die\n32 dies × 20 chips", VIOLET_L),
        ("gddr7_leader", "GDDR7 leader\n32 chips", BLUE)]

LABEL_C = {"custom_1x2_40x16": VIOLET, "custom_1die_32x20": "#4b3fa8", "gddr7_leader": "#1d5fae"}  # ≥ 4.5:1 on SURFACE

apply()
fig, ax = plt.subplots(figsize=(17, 4.6))
W = 0.78
ax.bar(0, 1.0, width=W, color=B300_C)
ax.text(0, 1.02, "1.00", ha="center", va="bottom", fontsize=25, color=INK)
centres = [0]
for i, (key, _, col) in enumerate(fams):
    c = 2.35 + i * 2.35
    centres.append(c)
    s, r = H[key]["score"], H[key]["corrected_best_layout"]
    ax.bar(c - 0.42, s, width=W, color=col)
    ax.bar(c + 0.42, r, width=W, color="white", edgecolor=col, hatch="//", lw=2.5)
    ax.text(c - 0.42, s + 0.02, f"{s:.2f}", ha="center", va="bottom", fontsize=25, color=INK)
    bold = "bold" if key in ("custom_1x2_40x16", "gddr7_leader") else None
    ax.text(c + 0.42, r + 0.02, f"{r:.2f}", ha="center", va="bottom", fontsize=25, color=INK, fontweight=bold)
    # real-traffic factor at the best layout (corrected = steady score × factor); other slides cite these
    f = H[key]["best_factor"]
    close(s * f, r, 6e-5, f"{key} score x factor")
    ax.text(c + 0.42, r / 2, f"×{f:.2f}", ha="center", va="center", fontsize=23, color=LABEL_C[key], fontweight="bold",
            bbox=dict(facecolor=SURFACE, edgecolor="none", pad=2))
ratio = H["ratios_to_gddr7_best_layout"]["custom_1x2_40x16"]   # quoted in the headline and lead, not drawn
ax.set_xticks(centres)
ax.set_xticklabels(["HGX B300"] + [f[1] for f in fams], fontsize=23, linespacing=1.0)
for t, (_, _, col) in zip(ax.get_xticklabels()[1:], fams):
    t.set_color(col if col != VIOLET_L else "#6f63c9")
ax.set_ylim(0, 1.13)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_yticklabels(["0", "0.25", "0.5", "0.75", "1"], fontsize=23)
ax.set_ylabel("Tokens per four-year $\n(HGX B300 = 1)", fontsize=23, linespacing=1.0, labelpad=14)
ax.grid(axis="y", color=GRID)
ax.set_xlim(-0.6, centres[-1] + 1.0)
# legend (drawn patches; matplotlib's legend hatch is too small to read at this size)
lx = 1.5
for k, (_, _, col) in enumerate(fams):   # steady-state swatch in the family colours (dark grey means DDR5 elsewhere)
    ax.add_patch(Rectangle((lx + k * 0.11, 1.0), 0.1, 0.1, facecolor=col, edgecolor="none", clip_on=False))
ax.text(lx + 0.45, 1.05, "steady state, search evaluator [model]", ha="left", va="center", fontsize=23, color=INK2)
ax.add_patch(Rectangle((lx, 0.83), 0.32, 0.1, facecolor="white", edgecolor=INK2, hatch="//", lw=2, clip_on=False))
ax.text(lx + 0.45, 0.93, "four-model score × R1 traffic factor (busiest group\n"
        "charged, best layout) [sim]; ×factor = R1 replay ÷ steady", ha="left", va="top", fontsize=23, color=INK2, linespacing=1.0)
fig.subplots_adjust(left=0.09, right=0.995, top=0.97, bottom=0.2)
save(fig, "fig_serving_check", tight=False)
print("EXP33 prereg factors", {k: round(H[k]["prereg_factor"], 3) for k, _, _ in fams}, "EXP31 prereg",
      {k: round(R31[k]["factor"], 3) for k in R31})
print({k: (H[k]["score"], H[k]["corrected_best_layout"]) for k, _, _ in fams}, "1x2/GDDR7", ratio, "v5.4", round(v54_ratio, 3))
