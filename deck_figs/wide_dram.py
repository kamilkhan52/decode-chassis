"""wide_dram.png (EXP38): can a custom DRAM die be made faster with more bank groups or a wider column path?

Left: a drawn sketch of the three column-path organisations scored in EXP38 (16 groups x 32 B now; 24 x 32 B;
16 x 64 B drawn as two ganged 32 B paths), each with its modelled payload per die.
Middle: DRAM die area including its link circuit (mm2), original vs either expansion, with the smallest tested die
that already fails the 40-die package geometry (diagnostics.json placement_sensitivity) as a dashed line.
Right: provisioned chassis power (kW) for the reference (120 GB/s, 16 GT/s link), the same core on a 24 GT/s link,
and 150 GB/s with a paid wider core (hatched: conditional, "if the larger dies fit"), with the 14 kW chassis limit.

No ratio axis (DECK_RULES): every axis is one quantity in real units.
Every number is read from results/EXP38 (figure_data.csv, diagnostics.json, analysis.json; repo 25c624c1) and
asserted against the research hand-off (PENDING_FROM_RESEARCH 2026-12-06 19:12 PT).
Run from the repo root: python3 -B deck_figs/wide_dram.py
"""
import csv

from fam_e_common import close, load
from matplotlib.patches import Rectangle
from style import GRID, INK, INK2, MUTED, RED, RES, SURFACE, VIOLET, apply, plt, save

# ---------------------------------------------------------------- inputs
rows = {r["case"]: r for r in csv.DictReader((RES / "EXP38/figure_data.csv").open())}
A = load("EXP38/analysis.json")
D = load("EXP38/diagnostics.json")
CP = D["conditional_power"]


def org(case):
    dev = A[case]["design"]["device"]
    o = dev["column_organization"]
    return o["bank_groups"], o["column_bytes"], dev["bandwidth_per_die_gbs"], dev["bit_density_gbit_mm2"]


ref, grp, wid = org("explicit_120_at_16"), org("more_groups_150_at_24"), org("wider_path_150_at_24")
assert ref[:2] == (16, 32) and grp[:2] == (24, 32) and wid[:2] == (16, 64)
assert ref[2] == 120 and grp[2] == wid[2] == 150
close(ref[3], 0.25, 1e-9, "reference density")
close(grp[3], 0.198, 1e-9, "more-groups density")
close(wid[3], 0.198, 1e-9, "wider-path density")

area_ref = float(rows["explicit_120_at_16"]["die_area_mm2"])
area_exp = float(rows["more_groups_150_at_24"]["die_area_mm2"])
close(area_ref, 91.36, 0.005, "reference die area")
close(area_exp, 110.27, 0.005, "expanded die area")
close(float(rows["wider_path_150_at_24"]["die_area_mm2"]), area_exp, 1e-9, "wider = more groups area")
close(float(rows["custom_120_at_16"]["die_area_mm2"]), area_ref, 1e-9, "archived custom area")

# smallest tested die that already fails the 40-die package geometry
fails = [p for p in D["placement_sensitivity"] if not p["passes_geometry"]]
first_fail = min(fails, key=lambda p: p["dram_die_mm2"])
close(first_fail["dram_die_mm2"], 94.36, 0.005, "first failing die area")
ok = [p for p in D["placement_sensitivity"] if p["passes_geometry"]]
assert len(ok) == 1 and abs(ok[0]["dram_die_mm2"] - area_ref) < 1e-6
close(ok[0]["worst_centreline_mm"], 21.202, 1e-6, "reference reach used")

p16 = float(rows["explicit_120_at_16"]["provisioned_W"]) / 1e3
p24 = float(rows["explicit_120_at_24"]["provisioned_W"]) / 1e3
p150 = float(rows["more_groups_150_at_24"]["conditional_provisioned_W_if_placed"]) / 1e3
p150_w = float(rows["wider_path_150_at_24"]["conditional_provisioned_W_if_placed"]) / 1e3
p150_legacy = float(rows["legacy_hbm_150_at_24"]["conditional_provisioned_W_if_placed"]) / 1e3
close(p16, 13.964, 0.0005, "reference provisioned kW")
close(p24, 14.431, 0.0005, "24 GT/s provisioned kW")
close(p150, 15.768, 0.0005, "150 GB/s conditional kW")
close(p150_w, p150, 1e-9, "wider = more groups power")
close(p150_legacy, 15.307, 0.0005, "legacy no-extra-energy control kW")
# conditional calculation reproduces the two physical controls
close(CP["explicit_120_at_16"]["provisioned_w_if_placed"] / 1e3, p16, 1e-6, "conditional reproduces 16 GT/s")
close(CP["explicit_120_at_24"]["provisioned_w_if_placed"] / 1e3, p24, 1e-6, "conditional reproduces 24 GT/s")
limit = (CP["explicit_120_at_16"]["provisioned_w_if_placed"] + CP["explicit_120_at_16"]["margin_w"]) / 1e3
close(limit, 14.0, 1e-9, "chassis limit")
assert rows["explicit_120_at_16"]["passes_hard_gates"] == "True"
assert rows["explicit_120_at_24"]["passes_hard_gates"] == "False"
assert rows["more_groups_150_at_24"]["passes_hard_gates"] == "False"

print(f"orgs {ref} {grp} {wid}; area {area_ref:.2f} -> {area_exp:.2f} (first fail {first_fail['dram_die_mm2']:.2f}); "
      f"kW {p16:.3f} {p24:.3f} {p150:.3f} (legacy {p150_legacy:.3f}); limit {limit}")

# ---------------------------------------------------------------- figure
apply()
FS = 22               # r37 visual B M4: shown at 1545 px (1.26 px per pt), so 21-22 pt = 26-28 px; nothing smaller
W, H = 17.0, 4.4
fig = plt.figure(figsize=(W, H))
GBOX = "#E8E6F7"
VIOLET_D = "#4b3fa8"

# --- left: sketch of the three column paths
SW = 5.4
ax = fig.add_axes([0, 0, SW / W, 1])
ax.set_xlim(0, SW)
ax.set_ylim(0, H)
ax.axis("off")


def path_row(y_top, title, groups, nbus, payload, col):
    ax.text(0.12, y_top, title, fontsize=FS - 1, color=INK, ha="left", va="top")      # 21 pt
    per_side = groups // 2
    x0, x1 = 0.12, 3.6
    pitch = (x1 - x0) / per_side
    s = pitch * 0.72
    bus_c = y_top - 0.86
    gap = 0.09 if nbus == 2 else 0.0
    bh = 0.075
    for k in range(nbus):
        yb = bus_c + (gap / 2 + bh / 2 if nbus == 2 else 0) * (1 if k == 0 else -1)
        ax.add_patch(Rectangle((x0, yb - bh / 2), x1 - x0 + 0.2, bh, fc=RED, ec="none"))
    for side in (1, -1):
        gy = bus_c + side * 0.2 + (0 if side == 1 else -s)
        for i in range(per_side):
            gx = x0 + i * pitch + (pitch - s) / 2
            ax.add_patch(Rectangle((gx, gy), s, s, fc=GBOX, ec=VIOLET, lw=1.4))
            cx = gx + s / 2
            ystub = gy if side == 1 else gy + s
            offs = (-0.035, 0.035) if nbus == 2 else (0.0,)
            for o in offs:
                ax.plot([cx + o, cx + o], [ystub, bus_c], color=RED, lw=1.6 if nbus == 2 else 2.2,
                        solid_capstyle="butt")
    ax.text(3.98, bus_c, f"{payload:g} GB/s", fontsize=FS, color=col, ha="left", va="center", fontweight="bold")


row_h = H / 3
path_row(H - 0.04, f"Now: {ref[0]} groups × {ref[1]} B", ref[0], 1, ref[2], VIOLET_D)
path_row(H - 0.04 - row_h, f"More groups: {grp[0]} × {grp[1]} B", grp[0], 1, grp[2], RED)
path_row(H - 0.04 - 2 * row_h, f"Wider: {wid[0]} × {wid[1]} B (2 paths)", wid[0], 2, wid[2], RED)

# --- middle: die area
bx = fig.add_axes([6.45 / W, 0.24, 4.1 / W, 0.62])     # r37: room above for a one-line horizontal axis title
xs = [0, 1]
bx.bar(0, area_ref, width=0.62, color=VIOLET)
bx.bar(1, area_exp, width=0.62, color="#A89FE6")
for x, v in zip(xs, (area_ref, area_exp)):
    bx.text(x, v + 2.5, f"{v:.1f}", ha="center", va="bottom", fontsize=FS, color=RED if x == 1 else INK,
            fontweight="bold" if x == 1 else None)   # the over-limit die in red (r18/r19)
bx.axhline(first_fail["dram_die_mm2"], color=RED, lw=2.5, ls=(0, (4, 3)))
bx.text(-0.45, 183, f"Dashed: above {first_fail['dram_die_mm2']:.0f} mm²,\n40 dies no longer fit",
        ha="left", va="top", fontsize=FS - 1, color=RED, linespacing=1.0, bbox=dict(fc=SURFACE, ec="none", pad=1))
bx.set_xticks(xs)
bx.set_xticklabels([f"Now\n{ref[3]:.3f} Gb/mm²", f"Either change\n{grp[3]:.3f} Gb/mm²"], fontsize=FS - 1,
                   linespacing=1.0)
bx.set_xlim(-0.5, 1.5)
bx.set_ylim(0, 185)
bx.set_yticks([0, 40, 80, 120])
bx.tick_params(axis="y", labelsize=FS - 1)
bx.tick_params(axis="x", length=0, pad=6)
bx.text(-0.1, 1.04, "18 Gb die with link circuit, mm²", transform=bx.transAxes, ha="left", va="bottom",
        fontsize=FS - 1, color=INK)
bx.grid(axis="y", color=GRID)

# --- right: provisioned chassis power
px = fig.add_axes([11.45 / W, 0.24, 5.5 / W, 0.62])
bars = [(f"{ref[2]:g} GB/s\n16 GT/s link", p16, "solid"),
        (f"{ref[2]:g} GB/s\n24 GT/s link", p24, "solid"),
        (f"{grp[2]:g} GB/s\nwider core", p150, "hatch")]
for i, (_, v, kind) in enumerate(bars):
    if kind == "solid":
        px.bar(i, v, width=0.64, color=VIOLET if v <= limit else "#A89FE6")
    else:
        px.bar(i, v, width=0.64, color="white", edgecolor=VIOLET, hatch="//", lw=2.5)
    px.text(i, v + 0.25, f"{v:.2f}", ha="center", va="bottom", fontsize=FS, color=INK if v <= limit else RED,
            fontweight="bold")
px.text(2, p150 + 2.9, "if the larger\ndies fit", ha="center", va="bottom", fontsize=FS - 1, color=VIOLET_D,
        linespacing=1.0)   # above the value, not over the hatch (r18/r19)
px.axhline(limit, color=RED, lw=2.5, ls=(0, (4, 3)))
px.text(-0.45, 25.1, f"Dashed: {limit:g} kW\nchassis limit", ha="left", va="top", fontsize=FS - 1, color=RED,
        linespacing=1.0)
px.set_xticks(range(3))
px.set_xticklabels([b[0] for b in bars], fontsize=FS - 1, linespacing=1.0)
px.tick_params(axis="x", length=0, pad=6)
px.set_xlim(-0.5, 2.5)
px.set_ylim(0, 25.5)
px.set_yticks([0, 5, 10, 15])
px.tick_params(axis="y", labelsize=FS - 1)
px.text(-0.08, 1.04, "Chassis power, provisioned, kW", transform=px.transAxes, ha="left", va="bottom",
        fontsize=FS - 1, color=INK)
px.grid(axis="y", color=GRID)

save(fig, "wide_dram", tight=False)
