"""para_shapes.png: where the design started, where it ended, and the HGX B300, drawn side by side (paradigm section).

Top row: one compute chip of each, drawn to the same scale in mm (die squares sized by die area, memory devices and HBM
stacks at their footprints; the package outline is the model's interposer, 1.2 x the silicon on it). Middle row: how
many chips one 10U box holds and how they are wired (not to scale). Bottom: memory bandwidth and capacity per chip and
per box. Every number from para_ours.py loaders:
  (a) GDDR7, 32 chips x 16 devices on a switch: results/EXP37/analysis.json gddr7.switch.design, built by the
      evaluator (die 499 mm2; device 14 x 12 mm, data/chassis_inputs_v3.yaml) [model];
  (b) HBM3E, 9 chips x 8 stacks, two logic dies, 3x3 torus: results/EXP43/v57_refine.json hbm3e.best [model];
  (c) HGX B300: data/specs.yaml gpu_systems.hgx_b300, data/chassis_inputs_v3.yaml (8 stacks), data/tech_envelope.yaml
      (two dies, about 1,600 mm2; 12-high 24 Gb stacks) [vendor spec].
Run: python3 -B deck_figs/para_shapes.py
"""
import json
import math
import re

from fam_e_common import load

from para_ours import b300, box, hbm_package, ours
from style import (REPO, BLUE, BLUE_L, HBM, HBM_L, INK, INK2, LIGHT, MUTED, ORANGE, ORANGE_L, SURFACE, apply, plt,
                   save)

O, G = ours(), b300()
a, h = O["gddr7"], O["hbm3e"]
assert (a["chips"], a["units"], a["unit_gb"]) == (32, 16, 4.0) and a["design"].get("fabric", "switch") == "switch"
assert (h["chips"], h["units"], h["logic_dies"], h["fabric"].shape) == (9, 8, 2, (3, 3))
assert (G["gpus"], G["stacks"], G["dies"]) == (8, 8, 2)
print(f"GDDR7 {a['tbs']:.2f} TB/s {a['gb']:.0f} GB x{a['chips']}; HBM3E {h['tbs']:.2f} TB/s {h['gb']:.0f} GB "
      f"x{h['chips']}; B300 {G['tbs']} TB/s {G['gb_marketed']} GB x{G['gpus']}")

HAND = int(re.search(r"(\d+) chips x 16 gddr7 x 3 GB", json.dumps(load("EXP06/summary.json"))).group(1))
assert HAND == 24                                       # the first hand design (results/EXP06/summary.json)
# lead text: nine is the search's best score, not the box's limit: ten chips fit (13.3 kW provisioned < 14 kW) and score
# 0.892 against 0.909 (results/EXP43/v57_refine.json hbm3e.top5; power from the evaluator, the file does not record it)
from para_ours import E  # noqa: E402
top = load("EXP43/v57_refine.json")["hbm3e"]["top5"]
ten = next(r for r in top if r["design"]["chips"] == 10 and r["design"]["flop_per_byte"] == 300.0)
assert round(ten["score"], 3) == 0.892 and top[0]["score"] == 0.909 and top[0]["design"]["chips"] == 9
assert round(E.provisioned_power_w(ten["design"]) / 1e3, 1) == 13.3 and round(h["kw_prov"], 1) == 12.2
# lead text: "4.3x the bandwidth and 3x the memory of a small one"
assert f"{h['tbs'] / a['tbs']:.1f}" == "4.3" and h["gb"] / a["gb"] == 3.0

apply()
FW, FH = 17.0, 5.9
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, FW)
ax.set_ylim(0, FH)
ax.set_aspect("equal")
ax.axis("off")

S = 0.031                       # inches per mm, the same for the three chips
CX = [2.8, 8.5, 14.17]         # column centres
YC = 3.98                       # chip row centre
YB = 2.06                       # box row centre
EDGE_B, EDGE_H, EDGE_O = "#1d5fae", "#7a2a68", "#b5481f"
FS_T, FS_L, FS_N = 27, 21, 24


def title(i, text):
    ax.text(CX[i], FH - 0.1, text, ha="center", va="top", fontsize=FS_T, color=INK, fontweight="bold")


def numbers(i, l1, l2, col):
    ax.text(CX[i], 0.98, l1, ha="center", va="center", fontsize=FS_N + 1, color=col, fontweight="bold")
    ax.text(CX[i], 0.42, l2, ha="center", va="center", fontsize=FS_N - 3, color=INK2)


def label(x, y, text, ha, xy=None):
    ax.text(x, y, text, ha=ha, va="center", fontsize=FS_L, color=INK2, linespacing=1.05, zorder=6)
    if xy:
        ax.plot([x + (-0.04 if ha == "left" else 0.04), xy[0]], [y, xy[1]], color=INK2, lw=1.2, zorder=6)


# (a) GDDR7 chip: die + 16 devices on the board ------------------------------------------------------------------------
title(0, f"Best GDDR7 design: {a['chips']} chips")
ax.text(CX[0], FH - 0.55, f"(search leader; first hand design: {HAND})", ha="center", va="top", fontsize=19,
        color=MUTED)
die = math.sqrt(a["die_mm2"])
dw, dh = a["unit_mm"]                                   # 14 x 12 mm device
gap, pitch = 6.0, 2.0
n_tb = 6                                                # devices per top / bottom row
n_lr = (a["units"] - 2 * n_tb) // 2                     # per left / right column
assert 2 * n_tb + 2 * n_lr == a["units"]
row_w = n_tb * dh + (n_tb - 1) * pitch                  # top row: 12 mm edges side by side
col_h = n_lr * dh + (n_lr - 1) * pitch
y_top = max(die / 2 + gap, col_h / 2 + pitch)
devs = []
for j in range(n_tb):
    x = -row_w / 2 + j * (dh + pitch)
    devs += [(x, y_top, dh, dw), (x, -y_top - dw, dh, dw)]
for j in range(n_lr):
    y = -col_h / 2 + j * (dh + pitch)
    x_side = die / 2 + gap + 2.0
    devs += [(x_side, y, dw, dh), (-x_side - dw, y, dw, dh)]
ext = max(row_w / 2, die / 2 + gap + 2 + dw) + 4
box(ax, CX[0] - ext * S, YC - (y_top + dw + 4) * S, 2 * ext * S, 2 * (y_top + dw + 4) * S, "#ecebe4", "#b9b7ad",
    lw=1.2, z=1)
for (x, y, w, hh) in devs:
    ax.plot([CX[0], CX[0] + (x + w / 2) * S], [YC, YC + (y + hh / 2) * S], color="#a9a79d", lw=1.0, zorder=2)
    box(ax, CX[0] + x * S, YC + y * S, w * S, hh * S, BLUE_L, EDGE_B, lw=1.3, z=3)
    # one channel position = two 16 Gb devices in clamshell (chassis_inputs_v3 gddr7 cap_gb_options note): split mark
    if w < hh:
        ax.plot([CX[0] + (x + w / 2) * S] * 2, [YC + (y + 1) * S, YC + (y + hh - 1) * S], color=EDGE_B, lw=1.0, zorder=4)
    else:
        ax.plot([CX[0] + (x + 1) * S, CX[0] + (x + w - 1) * S], [YC + (y + hh / 2) * S] * 2, color=EDGE_B, lw=1.0,
                zorder=4)
box(ax, CX[0] - die / 2 * S, YC - die / 2 * S, die * S, die * S, BLUE, EDGE_B, lw=1.6, z=4)
xr = CX[0] + ext * S
DEV_GB = a["unit_gb"] / 2                               # clamshell: two devices share one x32 channel
assert DEV_GB == 2.0 and "4 and 6 = clamshell" in open(REPO / "data/chassis_inputs_v3.yaml").read()
label(xr + 0.12, YC + 0.55, f"{2 * a['units']} GDDR7\ndevices\nof {DEV_GB:.0f} GB", "left", (xr - 0.05, YC + 0.75))
ax.text(xr + 0.12, YC - 0.22, f"({a['units']} channels)", ha="left", va="center", fontsize=19, color=INK2)
xl = CX[0] - ext * S
label(xl - 0.12, YC, f"compute\ndie\n{a['die_mm2']:.0f} mm²", "right", (CX[0] - die / 2 * S, YC))
# scale bar (the three chips share it)
sb = 20
xs0 = 6.0                                               # in the middle column, left of the interposer label
ax.plot([xs0, xs0 + sb * S], [YC - 0.6] * 2, color=INK, lw=3)
ax.text(xs0 + sb * S / 2, YC - 0.69, f"{sb} mm,\nsame scale", ha="center", va="top", fontsize=19, color=INK,
        linespacing=1.0)

# (b) HBM3E package --------------------------------------------------------------------------------------------------
title(1, f"Our best design: {h['chips']} big chips")
L = h["logic_mm2_on_pkg"] / h["logic_dies"]             # per logic die, incl. die-to-die area
st = math.sqrt(h["stack_mm2"])
assert abs(st - h["stack_edge_mm"]) < 1e-9             # HBM3E stack 11 x 11 mm
die_w = (h["units"] // 2) * st / h["logic_dies"]        # two stacks per die edge, top and bottom
gb = hbm_package(ax, CX[1], YC, S, dies=h["logic_dies"], die_w=die_w, die_h=L / die_w, n_stacks=h["units"],
                 st_w=st, st_h=st, die_fc=HBM, die_ec=EDGE_H, st_fc=HBM_L, st_ec=EDGE_H, serdes=False)
ox, oy, ow, oh = gb["outline"]
label(ox - 0.12, YC + 0.42, f"HBM3E\nstack\n{h['unit_gb']:.0f} GB", "right", (gb["stacks"][0].get_x() + 0.05,
                                                                            gb["stacks"][0].get_y() + 0.15))
label(ox + ow + 0.12, YC + 0.0, f"{h['logic_dies']} logic\ndies,\n{h['logic_mm2_on_pkg']:.0f} mm²", "left",
      (CX[1] + 0.35, YC))
ax.text(CX[1], oy - 0.08, "interposer", ha="center", va="top", fontsize=FS_L, color=INK2)

# (c) B300 GPU package -----------------------------------------------------------------------------------------------
title(2, f"HGX B300: {G['gpus']} GPUs")
Lb = G["die_mm2"] / G["dies"]
db = math.sqrt(Lb)                                      # square dies (schematic: aspect not public)
gc = hbm_package(ax, CX[2], YC, S, dies=G["dies"], die_w=db, die_h=db, n_stacks=G["stacks"], st_w=st, st_h=st,
                 die_fc=ORANGE, die_ec=EDGE_O, st_fc=ORANGE_L, st_ec=EDGE_O, serdes=False)
ox, oy, ow, oh = gc["outline"]
label(ox - 0.12, YC + 0.42, f"HBM3E\nstack\n{G['stack_gb']:.0f} GB", "right", (gc["stacks"][0].get_x() + 0.05,
                                                                             gc["stacks"][0].get_y() + 0.15))
label(ox + ow + 0.12, YC + 0.0, f"{G['dies']} GPU\ndies", "left", (CX[2] + 0.45, YC))
ax.text(CX[2], oy - 0.08, f"~{G['die_mm2']:,} mm² GPU die (split schematic)", ha="center", va="top", fontsize=20, color=INK2)


# box row --------------------------------------------------------------------------------------------------------------
def sq(x, y, s, fc, ec):
    box(ax, x - s / 2, y - s / 2, s, s, fc, ec, lw=1.3, z=4)


# (a) 32 chips on one switch
n = a["chips"] // 2
p = 0.29
xs = [CX[0] - (n - 1) * p / 2 + i * p for i in range(n)]
for x in xs:
    for y in (YB + 0.52, YB - 0.52):
        ax.plot([x, x], [y, YB], color=INK2, lw=1.2, zorder=2)
        sq(x, y, 0.19, BLUE, EDGE_B)
box(ax, xs[0] - 0.12, YB - 0.2, xs[-1] - xs[0] + 0.24, 0.4, LIGHT, INK2, lw=1.6, z=3, r=0.06)
ax.text(CX[0], YB, "switch", ha="center", va="center", fontsize=20, color=INK, zorder=5)

# (b) 3x3 torus
R, C = h["fabric"].shape
p = 0.5
x0, y0 = CX[1] - (C - 1) * p / 2 - 0.9, YB - (R - 1) * p / 2
for r in range(R):
    for c in range(C):
        x, y = x0 + c * p, y0 + r * p
        if c < C - 1:
            ax.plot([x, x + p], [y, y], color=INK2, lw=2.2, zorder=2)
        if r < R - 1:
            ax.plot([x, x], [y, y + p], color=INK2, lw=2.2, zorder=2)
        sq(x, y, 0.27, HBM, EDGE_H)
    for xa, xb in ((x0, x0 - 0.26), (x0 + (C - 1) * p, x0 + (C - 1) * p + 0.26)):
        ax.plot([xa, xb], [y0 + r * p] * 2, color=INK2, lw=2.2, zorder=2)
        ax.plot([xb], [y0 + r * p], marker="o", ms=6, mfc=SURFACE, mec=INK2, mew=1.8, zorder=3)
for c in range(C):
    for ya, yb in ((y0, y0 - 0.24), (y0 + (R - 1) * p, y0 + (R - 1) * p + 0.24)):
        ax.plot([x0 + c * p] * 2, [ya, yb], color=INK2, lw=2.2, zorder=2)
        ax.plot([x0 + c * p], [yb], marker="o", ms=6, mfc=SURFACE, mec=INK2, mew=1.8, zorder=3)
tx_ = x0 + (C - 1) * p + 0.45
ax.text(tx_, YB + 0.42, f"{R}×{C} torus,", ha="left", va="center", fontsize=FS_L, color=INK)
ax.text(tx_, YB + 0.08, "no switch", ha="left", va="center", fontsize=FS_L, color=INK)
ax.plot([tx_ + 0.08], [YB - 0.32], marker="o", ms=7, mfc=SURFACE, mec=INK2, mew=1.8)
ax.text(tx_ + 0.25, YB - 0.32, "link wraps round", ha="left", va="center", fontsize=19, color=INK2)
ax.text(tx_ + 0.25, YB - 0.6, "to the opposite edge", ha="left", va="center", fontsize=19, color=INK2)

# (c) 8 GPUs on NVLink switch chips
n = G["gpus"] // 2
p = 0.76
xs = [CX[2] - (n - 1) * p / 2 + i * p for i in range(n)]
for x in xs:
    for y in (YB + 0.55, YB - 0.55):
        ax.plot([x, x], [y, YB], color=INK2, lw=1.6, zorder=2)
        sq(x, y, 0.32, ORANGE, EDGE_O)
box(ax, xs[0] - 0.42, YB - 0.2, xs[-1] - xs[0] + 0.84, 0.4, LIGHT, INK2, lw=1.6, z=3, r=0.06)
ax.text(CX[2], YB, f"{G['nvswitch_chips']} NVSwitch chips", ha="center", va="center", fontsize=20, color=INK, zorder=5)

# numbers ----------------------------------------------------------------------------------------------------------------
numbers(0, f"{a['tbs']:.2f} TB/s · {a['gb']:.0f} GB per chip",
        f"{a['chips']} chips: {a['box_tbs']:.0f} TB/s · {a['box_gb'] / 1e3:.1f} TB  [model]", EDGE_B)
numbers(1, f"{h['tbs']:.1f} TB/s · {h['gb']:.0f} GB per chip",
        f"{h['chips']} chips: {h['box_tbs']:.0f} TB/s · {h['box_gb'] / 1e3:.1f} TB  [model]", HBM)
numbers(2, f"{G['tbs']:.1f} TB/s · {G['gb_marketed']} GB per GPU",
        f"{G['gpus']} GPUs: {G['box_tbs']:.0f} TB/s · {G['box_tb']:.1f} TB  [vendor spec]", EDGE_O)
for xv in (5.67, 11.33):
    ax.plot([xv, xv], [1.3, 2.8], color="#dcdad2", lw=1.5, zorder=0)

save(fig, "para_shapes", tight=False)
