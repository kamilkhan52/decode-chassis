"""para_maia.png: Microsoft Maia 200 from chip to a 6,144-chip Ethernet domain, drawn by us (paradigm section, 13 Dec 2026).

Three panels:
  1. one chip: one large TSMC 3 nm die (about 820 mm2) with six HBM3E stacks on an interposer, 272 MB of on-die SRAM
     and an on-die Ethernet NIC (schematic: the die is drawn as a near-reticle rectangle of that area and the six
     stacks three per side; Microsoft has not published a floorplan);
  2. a tray of four chips wired as a "fully connected quad": each chip has a direct, non-switched link to the other three;
  3. beyond the tray: trays plug into tier-0 Ethernet switches in each rack, tier-1 switches join racks, up to 6,144
     chips (about 48 per rack = 6,144 / 128 racks, derived).
Every number comes from data/accelerators_public.yaml (maia200.*), sourced to docs/lit/L_custom_accelerator_paradigm.md
(reference numbers there); derived values are computed here.
Colour: other vendors' chips are teal (not the chassis blue, the HBM-design plum or the GPU orange).
Run from the repo root: python3 -B deck_figs/para_maia.py
"""
import math

import yaml
from matplotlib.patches import FancyBboxPatch, Rectangle

from style import INK, INK2, LIGHT, REPO, TEAL, apply, plt, save

Y = yaml.safe_load((REPO / "data/accelerators_public.yaml").read_text())
M = {k: v["value"] for k, v in Y["maia200"].items() if isinstance(v, dict) and "value" in v}

# --- checks ----------------------------------------------------------------------------------------------------------
assert M["compute_dies"] == 1 and M["hbm_stacks"] == 6 and M["hbm_gen"] == "HBM3E"
assert M["chips_per_tray"] == 4 and M["switch_tiers"] == 2
topo = M["topology"]
assert "fully connected quad" in topo and "direct links" in topo and "two tiers of Ethernet switches" in topo
assert "on-die NIC" in M["scaleup_name"] and "Ethernet" in M["scaleup_name"]
quad_links = M["chips_per_tray"] * (M["chips_per_tray"] - 1) // 2                  # 6 links in a full quad
per_rack = M["chips_per_domain"] / M["racks_per_domain"]                            # 48 [derived]
assert per_rack == 48
assert M["scaleup_each_way_gbs"] * 2 / 1e3 == M["scaleup_tbs"]                     # 1.4 TB/s each way = 2.8 both
assert M["fp8_pflops"] == 5.0 and "over 5" in Y["maia200"]["fp8_pflops"]["note"]
stack_gb = M["hbm_gb"] / M["hbm_stacks"]                                            # 36 GB [derived]
print(f"Maia 200 {M['hbm_gb']} GB {M['hbm_tbs']} TB/s {M['fp4_pflops']} PF FP4 {M['sram_mb']} MB SRAM {M['power_w']} W;"
      f" die {M['die_mm2']} mm2; {stack_gb:.0f} GB/stack; {quad_links} quad links; {per_rack:.0f} chips/rack")

V, V_L, V_E = TEAL, "#cfe6e3", "#145e59"
NIC = "#0f3f3c"

apply()
FW, FH = 17.0, 5.75
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, FW)
ax.set_ylim(0, FH)
ax.set_aspect("equal")
ax.axis("off")
CX = [2.35, 7.15, 12.75]
YC = 3.2
FS_T, FS_L, FS_N = 26, 22, 24
FS_S = 21                                          # smallest label (27 px at the slide's 0.465 scale)
for xv in (4.75, 9.55):
    ax.plot([xv, xv], [0.12, FH - 0.12], color="#dcdad2", lw=1.5, zorder=0)


def box(x, y, w, h, fc, ec, lw=1.5, z=3, r=0.0, ls="-"):
    if r:
        p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z,
                           ls=ls)
    else:
        p = Rectangle((x, y), w, h, fc=fc, ec=ec, lw=lw, zorder=z, ls=ls)
    ax.add_patch(p)
    return p


def title(i, text):
    ax.text(CX[i], FH - 0.12, text, ha="center", va="top", fontsize=FS_T, color=INK, fontweight="bold")


def numbers(i, l1, l2):
    ax.text(CX[i], 1.0, l1, ha="center", va="center", fontsize=FS_N, color=V_E, fontweight="bold")
    ax.text(CX[i], 0.45, l2, ha="center", va="center", fontsize=FS_N - 2, color=INK2)


def label(x, y, text, ha, xy=None, fs=FS_L):
    ax.text(x, y, text, ha=ha, va="center", fontsize=fs, color=INK2, linespacing=1.05, zorder=6)
    if xy:
        ax.plot([x + (-0.04 if ha == "left" else 0.04), xy[0]], [y, xy[1]], color=INK2, lw=1.2, zorder=6)


# 1. one chip ----------------------------------------------------------------------------------------------------------
title(0, "One chip")
S = 0.064                                   # inches per mm (schematic die of the reported area, 26 mm wide)
die_w = 26.0
die_h = M["die_mm2"] / die_w
st = 11.0                                   # HBM3E stack footprint, about 11 x 11 mm
per_side = M["hbm_stacks"] // 2
gap = 1.2
PC = CX[0]
dx0, dy0 = PC - die_w * S / 2, YC - die_h * S / 2 + 0.05
pkg_w = die_w + 2 * (st + gap)
box(PC - pkg_w * S / 2 - 0.1, dy0 - 0.12, pkg_w * S + 0.2, die_h * S + 0.24, "#efeee8", "#8a877d", lw=1.6, z=1)
box(dx0, dy0, die_w * S, die_h * S, V, V_E, lw=1.6, z=3)
box(dx0 + 0.1, dy0 + 0.08, die_w * S - 0.2, 0.17, NIC, NIC, lw=0, z=4)            # NIC strip
pitch = die_h / per_side
for side in (-1, 1):
    xs = PC + side * (die_w / 2 + gap) * S - (st * S if side < 0 else 0)
    for j in range(per_side):
        box(xs, dy0 + (j * pitch + (pitch - st) / 2) * S, st * S, st * S, V_L, V_E, lw=1.3, z=3)
ax.text(PC, dy0 + die_h * S / 2 + 0.42, f"one die\n~{M['die_mm2']} mm²", ha="center", va="center", fontsize=FS_L,
        color="white", zorder=5, linespacing=1.05)
ax.text(PC, dy0 + die_h * S / 2 - 0.3, f"{M['sram_mb']} MB\nSRAM", ha="center", va="center", fontsize=FS_S,
        color="#d9efec", zorder=5, linespacing=1.05)
xr = PC + pkg_w * S / 2 + 0.1
top_stack_x = PC - (die_w / 2 + gap + st / 2) * S                                   # left column, top stack centre
top_stack_y = dy0 + (die_h - pitch / 2) * S
ax.text(PC - 0.62, dy0 + die_h * S + 0.42, f"HBM3E stack {stack_gb:.0f} GB", ha="left", va="center", fontsize=FS_L,
        color=INK2)
ax.plot([PC - 0.67, top_stack_x], [dy0 + die_h * S + 0.42, top_stack_y + 0.12], color=INK2, lw=1.2, zorder=6)
ax.text(PC, dy0 - 0.2, "dark strip: Ethernet NIC on the die", ha="center", va="top", fontsize=FS_S, color=INK2)
ax.text(PC, 1.52, "schematic, not to scale", ha="center", va="center", fontsize=FS_S, color="#8a877d", style="italic")
numbers(0, f"{M['hbm_gb']} GB · {M['hbm_tbs']:.0f} TB/s", f"{M['fp4_pflops']} PF FP4, >{M['fp8_pflops']:.0f} PF FP8 · {M['power_w']} W")

# 2. tray: fully connected quad ------------------------------------------------------------------------------------------
title(1, f"Tray: {M['chips_per_tray']} chips")
bw, bh = 3.0, 2.35
bx, by = CX[1] - bw / 2, YC - bh / 2 - 0.05
box(bx, by, bw, bh, "#ecebe4", "#b9b7ad", lw=1.4, z=1, r=0.06)
cs, half = 0.62, 0.72
pts = [(CX[1] - half, by + bh / 2 - half * 0.85), (CX[1] + half, by + bh / 2 - half * 0.85),
       (CX[1] - half, by + bh / 2 + half * 0.85), (CX[1] + half, by + bh / 2 + half * 0.85)]
n = 0
for i in range(4):
    for j in range(i + 1, 4):
        ax.plot([pts[i][0], pts[j][0]], [pts[i][1], pts[j][1]], color=INK2, lw=2.6, zorder=2)
        n += 1
assert n == quad_links
for (x, y) in pts:
    ax.plot([x, x + (0.62 if x > CX[1] else -0.62)], [y, y], color="#555555", lw=2.2, ls=(0, (3, 2)), zorder=2)
    box(x - cs / 2, y - cs / 2, cs, cs, V, V_E, lw=1.6, z=4)
ax.text(CX[1], by - 0.1, "direct links, no switch", ha="center", va="top", fontsize=FS_S, color=INK2)
ax.text(CX[1], by + bh + 0.1, "dashed: Ethernet to switches", ha="center", va="bottom", fontsize=FS_S,
        color=INK2)
numbers(1, f"{M['scaleup_each_way_gbs'] / 1e3:.1f} TB/s each way per chip", "shared: 3 partners + switches")

# 3. beyond the tray: two tiers of Ethernet switches ---------------------------------------------------------------------
title(2, f"Beyond the tray: up to {M['chips_per_domain']:,} chips")
racks_x = [CX[2] - 2.55 + i * 1.65 for i in range(3)]
rw, rh = 1.25, 2.3
ry = YC - 1.45
t1_y = ry + rh + 0.42
box(racks_x[0] - 0.05, t1_y, racks_x[-1] - racks_x[0] + rw + 0.1, 0.4, LIGHT, INK2, lw=1.6, z=3, r=0.06)
ax.text((racks_x[0] + racks_x[-1] + rw) / 2, t1_y + 0.2, "tier-1 Ethernet switches", ha="center", va="center",
        fontsize=FS_S, color=INK, zorder=5)
for rx in racks_x:
    box(rx, ry, rw, rh, "none", "#9a988f", lw=1.6, z=1, r=0.04)
    t0y = ry + rh - 0.42
    box(rx + 0.1, t0y, rw - 0.2, 0.32, LIGHT, INK2, lw=1.4, z=3, r=0.04)
    ax.text(rx + rw / 2, t0y + 0.16, "tier-0", ha="center", va="center", fontsize=FS_S, color=INK, zorder=5)
    ax.plot([rx + rw / 2] * 2, [t0y + 0.32, t1_y], color=INK2, lw=1.8, zorder=2)
    for k in range(3):                                     # three tray icons per rack (each a quad)
        ty = ry + 0.15 + k * 0.58
        tx = rx + 0.2                                      # tray drawn as a 2 x 2 quad, as in the tray panel
        box(tx, ty, 0.5, 0.46, "#e4e3dc", "#b9b7ad", lw=1.0, z=2)
        for qx in range(2):
            for qy in range(2):
                box(tx + 0.07 + qx * 0.21, ty + 0.06 + qy * 0.2, 0.15, 0.14, V, V_E, lw=0.8, z=3)
        xb = rx + rw - 0.32                                # tray-to-tier-0 bus, well inside the rack outline
        ax.plot([tx + 0.5, xb, xb], [ty + 0.23, ty + 0.23, t0y], color=INK, lw=1.5, zorder=2)
ax.text(racks_x[-1] + rw + 0.15, ry + rh / 2, "…", ha="left", va="center", fontsize=30, color=INK2)
ax.text(CX[2] - 0.35, ry - 0.12, f"{M['racks_per_domain']} racks of ~{per_rack:.0f} chips (trays schematic)",
        ha="center", va="top", fontsize=FS_S, color=INK2)
numbers(2, "Ethernet carries all traffic beyond the tray", f"{M['switch_tiers']} tiers of Ethernet switches")

save(fig, "para_maia", tight=False)
