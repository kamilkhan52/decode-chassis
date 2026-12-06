"""fig_cacti_area.png (EXP25): CACTI whole-die area estimate vs measured 16 Gb DDR5 die outlines.

Per die (SK hynix 1b, Micron 1-beta), the measured die outline (grey) vs our scaled CACTI estimate stacked as
cells + check storage, bank circuits and CACTI's die-wide allowance (blue shades), with the +20 % error limit
marked on each measured outline and the signed error labelled.
Data: results/EXP25/analysis.json -> cases[primary_case].transfers[die].{payload_cells_mm2, ecc_cells_mm2,
central.{bank_circuits_mm2, die_allowance_mm2, die_mm2, signed_error}}, anchors[die].die_mm2, error_limit.
"""
from fam_e_common import close, load
from style import BLUE, BLUE_L, GRID, INK, INK2, RED, SURFACE, apply, plt, save
from matplotlib.patches import Patch

apply()
d = load("EXP25/analysis.json")
assert d["primary_case"] == "ddr5_32nm_512r", d["primary_case"]
LIMIT = close(d["error_limit"], 0.20, 1e-9, "error limit")
T = d["cases"][d["primary_case"]]["transfers"]
DIES = [("sk_hynix_1b", "SK hynix 16 Gb DDR5 (1b)"), ("micron_1beta", "Micron 16 Gb DDR5 (1β)")]
EXP = {"sk_hynix_1b": (37.98, 55.43, 22.82, 18.65, 13.96, 0.459),
       "micron_1beta": (36.00, 58.97, 24.28, 19.84, 14.85, 0.638)}
SEG = [("cells + check storage", BLUE), ("bank circuits", "#6fa3e3"), ("die-wide allowance", BLUE_L)]

fig, ax = plt.subplots(figsize=(17, 6.0))
H, STEP = 0.36, 1.45
for i, (key, name) in enumerate(DIES):
    t, c = T[key], T[key]["central"]
    meas = d["anchors"][key]["die_mm2"]
    segs = [t["payload_cells_mm2"] + t["ecc_cells_mm2"], c["bank_circuits_mm2"], c["die_allowance_mm2"]]
    m, tot, s1, s2, s3, err = EXP[key]
    close(meas, m, 0.006, f"{key} measured"); close(c["die_mm2"], tot, 0.006, f"{key} CACTI die")
    for v, e, w in zip(segs, (s1, s2, s3), ("cells", "bank", "allowance")):
        close(v, e, 0.006, f"{key} {w}")
    close(sum(segs), c["die_mm2"], 0.01, f"{key} stack sums to die")
    close(c["signed_error"], err, 0.0006, f"{key} error")
    close(c["signed_error"], c["die_mm2"] / meas - 1, 1e-6, f"{key} error definition")
    y0 = i * STEP
    ax.text(0, y0, name, ha="left", va="center", fontsize=27, color=INK)
    yb_m, yb_c = y0 + 0.42, y0 + 0.42 + H + 0.04
    ax.barh(yb_m, meas, height=H, color=INK2)
    ax.text(0.8, yb_m, "measured", ha="left", va="center", fontsize=24, color="white", fontweight="bold")
    ax.text(meas - 0.6, yb_m, f"{meas:.1f} mm²", ha="right", va="center", fontsize=25, color="white")
    lim = meas * (1 + LIMIT)
    ax.plot([lim, lim], [yb_m - H / 2 - 0.05, yb_c + H / 2 + 0.05], color=RED, linewidth=3, linestyle=(0, (4, 2)))
    left = 0
    for (lab, col), v in zip(SEG, segs):
        ax.barh(yb_c, v, left=left, height=H, color=col, edgecolor="white", linewidth=1.5)
        ax.text(left + v / 2, yb_c, f"{v:.1f}", ha="center", va="center", fontsize=24,
                color="white" if col != BLUE_L else INK)
        left += v
    ax.text(left + 0.6, yb_c, f"{c['die_mm2']:.1f} mm²  ", ha="left", va="center", fontsize=25, color=INK)
    ax.text(left + 8.4, yb_c, f"+{c['signed_error'] * 100:.1f}%", ha="left", va="center", fontsize=26,
            color=RED, fontweight="bold")
ax.text(EXP["sk_hynix_1b"][0] * (1 + LIMIT) + 0.5, -0.05 + 0.42 - H, f"+{LIMIT * 100:.0f}% limit",
        ha="left", va="bottom", fontsize=24, color=RED)
ax.set_ylim(STEP + 0.42 + 2 * H + 0.2, -0.4)
ax.set_yticks([])
ax.set_xlim(0, 75.5)
ax.set_xticks(range(0, 61, 10))
ax.set_xlabel("Whole-die area (mm²)", fontsize=26)
ax.spines["left"].set_visible(False)
ax.grid(axis="x", color=GRID)
handles = [Patch(color=INK2, label="measured outline")] + [Patch(color=col, label=f"CACTI: {lab}" if j == 0 else lab)
                                                         for j, (lab, col) in enumerate(SEG)]
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=24,
           handlelength=1.1, columnspacing=1.2, handletextpad=0.4)
fig.subplots_adjust(left=0.02, right=0.985, bottom=0.15, top=0.88)
save(fig, "fig_cacti_area", tight=False)
