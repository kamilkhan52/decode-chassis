"""fig_die_bw_explainer.png: explainer for slide `die_bw_explainer` (how much bandwidth one DRAM die can give).

Left: a drawn DRAM die. Banks open rows into sense amplifiers (activation limit 4 x page / tFAW), each bank group
sends one column access per tCCD_L onto the die's shared data path (column-path limit = bank groups x column access
/ tCCD_L), and the die-to-die link carries the data to the logic chip (whole UCIe-S x16 modules).
Right: bandwidth per die (GB/s), one quantity on one axis: the three datapath classes the evaluator allows
(search/device.py COLUMN_PATH, by bit density), the HBM4-class favourable value used only in S3 sensitivity
(COLUMN_PATH_FAVOURABLE), and the first full search's withdrawn designs (EXP10), with the activation limit (the only
per-die check before evaluator v4) as a dashed line.

Every number is read, not typed:
  * data/tech_envelope.yaml: dram_tFAW_ns (typical 16, high 25 -> the 2 KB page bin uses 20 ns, see its note),
    dram_row_page_size_bytes, dram_tCCD_L_ns (typical 5), dram_column_access_bits (high 256 = the 32 B atom of
    every high-bandwidth type), dram_activation_limited_bandwidth_per_die_GBps (high 410);
    bank groups = 32 banks / 4 per group, from the Micron 16 Gb DDR5 datasheet quote in
    dram_banks_per_independent_channel ("8 / 4 / 32 (x4, x8)").
  * search/device.py (imported read-only): COLUMN_PATH, COLUMN_PATH_FAVOURABLE, REF_DENSITY, ucie_s_link.
  * results/EXP10/analysis_v3_as_run.json top10[0]: the withdrawn run's best design (score 1.40, 313.1 GB/s per die).
  * results/S3/review_custom_die_feasibility.md: the design the fresh-agent review examined (281.1 GB/s per die).
  * results/EXP33/analysis.json v5.3 best_by_split: the custom die the grids use now (120 GB/s, 0.25 Gb/mm2).
Run from the repo root: python3 -B deck_figs/die_bw_explainer.py
"""
import json
import re
import sys

import yaml
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from style import GRID, INK, INK2, LIGHT, MUTED, RED, REPO, RES, SURFACE, VIOLET, apply, plt, save

sys.path.insert(0, str(REPO))
from search import device as dev  # noqa: E402  (read-only import of the evaluator's constants)

apply()

# ---------------------------------------------------------------- inputs
env = yaml.safe_load((REPO / "data/tech_envelope.yaml").read_text())
E = {e["name"]: e for sec in env.values() if isinstance(sec, list) for e in sec if isinstance(e, dict) and "name" in e}
tccd = E["dram_tCCD_L_ns"]["typical"]                               # 5 ns
col_bits = E["dram_column_access_bits"]["high"]                     # 256 b = 32 B
quote = E["dram_banks_per_independent_channel"]["sources"][0]["quote"]
m = re.search(r"(\d+) / (\d+) / (\d+) \(x4, x8\)", quote)
bank_groups, banks_per_group, banks = (int(x) for x in m.groups())  # 8, 4, 32
page_2k = E["dram_row_page_size_bytes"]["high"] // 2                # 2048 B (x16 page; 4096 is LPDDR5X 8-bank mode)
assert page_2k == 2048
tfaw_2k = 20.0  # ns: tFAW_2K bin quoted in dram_tFAW_ns / dram_activation_limited_bandwidth_per_die_GBps sources
assert "20ns" in E["dram_activation_limited_bandwidth_per_die_GBps"]["sources"][0]["quote"]
act_limit = E["dram_activation_limited_bandwidth_per_die_GBps"]["high"]     # 410
assert abs(4 * page_2k / tfaw_2k - act_limit) < 1.0

col_path = bank_groups * col_bits / 8 / tccd                         # GB/s
assert abs(col_path - dev.COLUMN_PATH[-1][1]) < 1e-9, (col_path, dev.COLUMN_PATH)
(hbm_dens, hbm_bw), (gd_dens, gd_bw), (_, ddr_bw) = dev.COLUMN_PATH
hbm4_bw = dev.COLUMN_PATH_FAVOURABLE[0][1]
link16 = dev.ucie_s_link(gd_bw, 16)
link24_max = dev.PAYLOAD_MAX * 4 * 16 * 24 / 8
assert link16["modules"] == 4

ex10 = json.loads((RES / "EXP10/analysis_v3_as_run.json").read_text())
best10 = ex10["top10"][0]
w_hi = best10["design"]["device"]["bandwidth_per_die_gbs"]          # 313.1
w_dens = best10["design"]["device"]["bit_density_gbit_mm2"]          # 0.565
w_score = best10["score"]
rev = (RES / "S3/review_custom_die_feasibility.md").read_text()
w_lo = float(re.search(r"at ([0-9.]+) GB/s per die", rev).group(1))  # 281.1

ex33 = json.loads((RES / "EXP33/analysis.json").read_text())
now = ex33["v5.3"]["best_by_split"]["1x2"]["design"]["device"]
assert now["bandwidth_per_die_gbs"] == gd_bw and now["bit_density_gbit_mm2"] == gd_dens

print(f"column path {col_path} GB/s; activation {act_limit}; classes {dev.COLUMN_PATH}; HBM4 fav {hbm4_bw}; "
      f"link 16 GT/s 4 modules payload {dev.PAYLOAD_MAX * link16['raw_gbs']:.0f}, 24 GT/s {link24_max:.0f}; "
      f"withdrawn {w_lo}-{w_hi} at {w_dens} (score {w_score}); now {now}")

# ---------------------------------------------------------------- figure
FS = 21          # 21 pt = 29 px on the slide (figure shown 1:1, 1 inch = 100 px)
W, H = 17.0, 4.5
fig = plt.figure(figsize=(W, H))
DW = 9.6                                              # diagram panel width (in); 1 unit = DW / 12.2 in
ax = fig.add_axes([0, 0, DW / W, 1])
ax.set_xlim(0, 12.2)
ax.set_ylim(-0.25, -0.25 + H * 12.2 / DW)
ax.set_aspect("equal")
ax.axis("off")

GBOX = "#E8E6F7"   # bank-group fill (violet tint: memory die)
BANK = "#FFFFFF"

# die outline
die = FancyBboxPatch((0.15, 0.25), 4.55, 3.75, boxstyle="round,pad=0,rounding_size=0.12",
                     fc="#F4F3EE", ec=INK2, lw=2.5)
ax.add_patch(die)
ax.text(0.25, 4.13, "One DRAM die (DDR5-class)", fontsize=FS, color=INK, ha="left", va="bottom", fontweight="bold")

# 8 bank groups (2 rows x 4), 4 banks each; central data path between the rows
gx = [0.35, 1.45, 2.55, 3.65]
gw, gh = 0.95, 1.12
rows_y = [2.62, 0.48]
bus_y = 2.155
for ry in rows_y:
    for x in gx:
        ax.add_patch(Rectangle((x, ry), gw, gh, fc=GBOX, ec=VIOLET, lw=1.8))
        for i in range(2):
            for j in range(2):
                ax.add_patch(Rectangle((x + 0.08 + i * 0.43, ry + 0.1 + j * 0.5), 0.36, 0.42, fc=BANK, ec=VIOLET,
                                       lw=1.0))
        # column-path stub from the group to the shared data path
        cx = x + gw / 2
        y0 = ry if ry > bus_y else ry + gh
        ax.plot([cx, cx], [y0, bus_y], color=RED, lw=3, solid_capstyle="butt")
# shared data path (the column path) to the die edge, then the die-to-die link block on the edge
ax.add_patch(Rectangle((0.35, bus_y - 0.09), 4.35, 0.18, fc=RED, ec="none"))
ax.add_patch(Rectangle((4.62, bus_y - 0.45), 0.24, 0.9, fc=INK2, ec="none"))      # link PHY on the die edge
ax.add_patch(FancyArrowPatch((4.9, bus_y), (5.55, bus_y), arrowstyle="-|>", mutation_scale=28, color=INK2, lw=3))
ax.text(5.25, bus_y + 0.3, "logic\nchip", fontsize=FS, color=INK2, ha="center", va="bottom", linespacing=1.0)


def badge(x, y, n, col):
    ax.add_patch(Circle((x, y), 0.25, fc=col, ec="none", zorder=5))
    ax.text(x, y - 0.01, str(n), fontsize=FS - 2, color="white", ha="center", va="center", fontweight="bold", zorder=6)


badge(0.35, 3.74, 1, VIOLET)
badge(2.0, bus_y, 2, RED)
badge(4.74, bus_y - 0.65, 3, INK2)

tx = 6.75
ax.text(tx, 5.25, "Opening rows: at most 4 rows of\n2 KB every 20 ns = %d GB/s" % round(act_limit),
        fontsize=FS, color=INK, ha="left", va="top", linespacing=1.15)
ax.text(tx, 3.85, "Shared column path: %d groups,\neach 32 B per %g ns = %.1f GB/s" % (bank_groups, tccd, col_path),
        fontsize=FS, color=RED, ha="left", va="top", linespacing=1.15, fontweight="bold")
ax.text(tx, 2.45, "Link: %d wires at %d Gb/s each\ncarry ≤ %d GB/s"
        % (link16["modules"] * 16, 16, round(dev.PAYLOAD_MAX * link16["raw_gbs"])),
        fontsize=FS, color=INK2, ha="left", va="top", linespacing=1.15)
ax.text(tx, 1.0, "The slowest stage sets the die’s\nbandwidth: here the column path.",
        fontsize=FS, color=INK, ha="left", va="top", linespacing=1.15, style="italic")
for yy, n, col in ((5.03, 1, VIOLET), (3.63, 2, RED), (2.23, 3, INK2)):
    badge(tx - 0.38, yy, n, col)

# ---------------------------------------------------------------- bars
# density shown as % of typical DDR5 (dev.REF_DENSITY = 0.431 Gb/mm2); price per GB vs DDR5 = max(1, 0.431 / density)
def pct(d):
    return round(100 * d / dev.REF_DENSITY)


def px(d):
    return max(1.0, dev.REF_DENSITY / d)


w_top = max(r["design"]["device"]["bandwidth_per_die_gbs"] for r in ex10["top10"])   # 323.1: top of the ten best
bx = fig.add_axes([12.75 / W, 0.17, 4.05 / W, 0.80])
rows = [
    ("DDR5-class", "full density, 1× $/GB", ddr_bw, INK2, None),
    ("Custom die now", "%d %% density, %.1f× $/GB" % (pct(gd_dens), px(gd_dens)), gd_bw, VIOLET, None),
    ("HBM3E-class", "%d %% density, %.1f× $/GB" % (pct(hbm_dens), px(hbm_dens)), hbm_bw, "#A89FE6", None),
    ("HBM4-class: test", "only, not in search", hbm4_bw, "#DAD6F3", None),
    ("Withdrawn designs", "densest DDR5 (%d %%)" % pct(w_dens), w_top, RED, w_lo),
]
ys = list(range(len(rows)))[::-1]
for y, (name, dens, v, col, lo) in zip(ys, rows):
    bx.barh(y, v, height=0.62, color=col, edgecolor="none")
    lab = f"{lo:.0f}–{v:.0f}" if lo else f"{v:g}"
    if lo:
        bx.text(lo - 8, y, lab, va="center", ha="right", fontsize=FS, color="white", fontweight="bold")
    else:
        bx.text(v + 8, y, lab, va="center", ha="left", fontsize=FS, color=INK,
                fontweight="bold" if name.startswith("Custom") else "normal")
    if lo:
        bx.plot([lo, lo], [y - 0.31, y - 0.18], color="white", lw=2.5)
        bx.plot([lo, lo], [y + 0.18, y + 0.31], color="white", lw=2.5)
bx.set_yticks(ys)
bx.set_yticklabels([f"{r[0]}\n{r[1]}" for r in rows], fontsize=FS - 2, linespacing=1.0)
bx.tick_params(axis="y", length=0, pad=8, labelcolor=INK)
bx.axvline(act_limit, color=MUTED, lw=2.5, ls=(0, (4, 3)))
bx.text(act_limit - 14, ys[0] + 0.55, "row-opening\nceiling %d" % round(act_limit), fontsize=FS, color=INK2,
        ha="right", va="top", linespacing=1.0, zorder=4,
        bbox=dict(fc=SURFACE, ec="none", pad=2))
bx.set_xlim(0, 450)
bx.set_ylim(-0.55, len(rows) - 0.45)
bx.set_xticks([0, 100, 200, 300, 400])
bx.tick_params(axis="x", labelsize=FS - 2)
bx.set_xlabel("Bandwidth per DRAM die (GB/s)", fontsize=FS - 1)
bx.grid(axis="x", color=GRID)
bx.spines["left"].set_visible(False)

save(fig, "fig_die_bw_explainer", tight=False)
