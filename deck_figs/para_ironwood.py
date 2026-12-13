"""para_ironwood.png: Google Ironwood (TPU7x) from chip to pod, drawn by us (paradigm section, 13 Dec 2026).

Four panels, left to right, each a step up in scale:
  1. one chip: two compute chiplets side by side with eight HBM3E stacks on an interposer (schematic: Google shows the
     two TensorCore chiplets and 8 stacks on Hot Chips 2025 slide 20; stack placement drawn two per die edge);
  2. a tray of four liquid-cooled chips, wired to each other on the board, cables leaving for the rest of the cube;
  3. a rack: 16 trays = a 64-chip cube wired as a 4x4x4 3-D torus on copper (each chip has 6 neighbours);
  4. a pod: 144 cubes = 9,216 chips joined on their faces by optical circuit switches.
Every number comes from data/accelerators_public.yaml (ironwood.*), itself sourced to
docs/lit/L_custom_accelerator_paradigm.md (reference numbers there); derived values are computed here and checked.
Colour: other vendors' chips are teal (not the chassis blue, the HBM-design plum or the GPU orange).
Run from the repo root: python3 -B deck_figs/para_ironwood.py
"""
import yaml
from matplotlib.patches import FancyBboxPatch, Rectangle

from fam_e_common import close
from style import INK, INK2, LIGHT, MUTED, REPO, SURFACE, TEAL, apply, plt, save

Y = yaml.safe_load((REPO / "data/accelerators_public.yaml").read_text())
I = {k: v["value"] for k, v in Y["ironwood"].items() if isinstance(v, dict) and "value" in v}
TAG = {k: v.get("tag") for k, v in Y["ironwood"].items() if isinstance(v, dict)}

# --- checks: the drawing must agree with the file -----------------------------------------------------------------
assert I["compute_dies"] == 2 and I["hbm_stacks"] == 8 and I["hbm_gen"] == "HBM3E"
assert I["chips_per_tray"] == 4 and I["chips_per_rack"] == 64 and I["cube_shape"] == [4, 4, 4]
nx, ny, nz = I["cube_shape"]
assert nx * ny * nz == I["chips_per_rack"]
trays_per_rack = I["chips_per_rack"] // I["chips_per_tray"]                      # 16 [derived]
cubes = I["chips_per_pod"] // I["chips_per_rack"]                                 # 144 [derived]
assert cubes * I["chips_per_rack"] == I["chips_per_pod"] and trays_per_rack == 16 and cubes == 144
close(I["ici_links"] * I["ici_link_gbs"] / 1e3, I["scaleup_tbs"], 1e-9, "6 links x 200 GB/s = 1.2 TB/s")
assert I["ici_links"] == 6                                                        # one per 3-D torus neighbour
close(I["chips_per_pod"] * I["hbm_gb"] / 1e6, I["pod_hbm_pb"], 0.005, "pod HBM = 9,216 x 192 GB")
close(I["pod_power_mw"] * 1e6 / I["chips_per_pod"], I["power_w"], 15, "all-in W per chip = pod MW / chips")
TOPO = Y["ironwood"]["topology"]["value"]
assert "copper neighbour links" in TOPO and "wrap-around links and links between cubes via optical circuit switches" in TOPO
assert I["wrap_links_via_ocs"] is True                                            # TPU v4 paper, Cloud TPU docs
close(I["scaleup_each_way_gbs"] * 2 / 1e3, I["scaleup_tbs"], 1e-9, "1.2 TB/s both ways = 2 x 600 GB/s")
assert I["cooling"] == "liquid"
stack_gb = I["hbm_gb"] / I["hbm_stacks"]                                          # 24 GB per stack [derived]
print(f"Ironwood {I['hbm_gb']} GB {I['hbm_tbs']} TB/s {I['fp8_pflops']} PF FP8; {stack_gb:.0f} GB/stack; "
      f"{trays_per_rack} trays/rack; {cubes} cubes; pod {I['pod_hbm_pb']} PB; {I['power_w']} W all-in")

V, V_L, V_E = TEAL, "#cfe6e3", "#145e59"          # other vendor's chip: teal
COOL = "#0f3f3c"                                   # liquid loop: solid dark teal (dashes mean optical wrap) (blue = GDDR7 chassis)

apply()
FW, FH = 17.0, 5.75
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, FW)
ax.set_ylim(0, FH)
ax.set_aspect("equal")
ax.axis("off")
CX = [1.8, 5.5, 9.85, 14.65]
YC = 3.25
FS_T, FS_L, FS_N = 26, 22, 24
FS_S = 21                                          # smallest label (27 px at the slide's 0.465 scale)
for xv in (3.6, 7.4, 12.3):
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


# 1. one chip ---------------------------------------------------------------------------------------------------------
title(0, "One chip (TPU7x)")
dw, dh, st, g = 0.7, 0.98, 0.31, 0.05
W = 2 * dw
PC = CX[0] - 0.42                                   # package centre (labels on its right)
x0, y0 = PC - W / 2, YC - dh / 2
box(x0 - 0.13, y0 - st - 0.17, W + 0.26, dh + 2 * st + 0.34, "#efeee8", "#8a877d", lw=1.6, z=1)      # interposer
for i in range(I["compute_dies"]):
    box(x0 + i * dw + (g / 2 if i else 0), y0, dw - g / 2, dh, V, V_E, lw=1.6, z=3)
per_edge = I["hbm_stacks"] // (2 * I["compute_dies"])                                     # 2 stacks per die edge
for i in range(I["compute_dies"]):
    for j in range(per_edge):
        xs = x0 + i * dw + 0.03 + j * (dw / per_edge)
        for ys in (y0 + dh + 0.05, y0 - st - 0.05):
            box(xs, ys, st, st - 0.02, V_L, V_E, lw=1.3, z=3)
label(x0 + W + 0.25, YC + 0.95, f"HBM3E\nstack\n{stack_gb:.0f} GB", "left", (x0 + W - 0.1, y0 + dh + 0.2))
label(x0 + W + 0.25, YC - 0.35, "compute\nchiplet", "left", (x0 + W - 0.2, YC - 0.2))
ax.text(PC, y0 - st - 0.28, "interposer", ha="center", va="top", fontsize=FS_S, color=INK2)
ax.text(CX[0], 1.62, "schematic, not to scale", ha="center", va="center", fontsize=FS_S, color="#8a877d",
        style="italic")
numbers(0, f"{I['hbm_gb']} GB · {I['hbm_tbs']} TB/s", f"{I['fp8_pflops']:.1f} PF FP8")

# 2. tray of four ------------------------------------------------------------------------------------------------------
title(1, f"Tray: {I['chips_per_tray']} chips")
bw, bh = 2.75, 2.15
bx, by = CX[1] - bw / 2, YC - bh / 2 + 0.05
box(bx, by, bw, bh, "#ecebe4", "#b9b7ad", lw=1.4, z=1, r=0.06)
cs, px, py = 0.62, 0.95, 0.92
pos = [(CX[1] - px / 2 + c * px, by + bh / 2 - py / 2 + r * py) for r in range(2) for c in range(2)]
for (x, y) in pos:                                   # on-board copper links between the four, stubs to other trays
    for (x2, y2) in pos:
        if (x2 > x and y2 == y) or (y2 > y and x2 == x):
            ax.plot([x, x2], [y, y2], color=INK2, lw=2.4, zorder=2)
    sx = -1 if x < CX[1] else 1
    sy = -1 if y < by + bh / 2 else 1
    ax.plot([x, x + sx * 0.55], [y, y], color=INK2, lw=2.4, zorder=2)
    ax.plot([x, x], [y, y + sy * 0.62], color=INK2, lw=2.4, zorder=2)
for (x, y) in pos:
    box(x - cs / 2, y - cs / 2, cs, cs, V, V_E, lw=1.6, z=4)
    box(x - cs / 2 + 0.1, y - cs / 2 + 0.1, cs - 0.2, cs - 0.2, "#7fb7b2", V_E, lw=1.0, z=5)     # cold plate
# liquid loop over the cold plates
lx = [bx + 0.1, pos[0][0], pos[1][0], pos[1][0], pos[3][0], pos[2][0], bx + 0.1]
ly = [pos[0][1] - 0.02, pos[0][1] - 0.02, pos[1][1] - 0.02, pos[3][1] + 0.02, pos[3][1] + 0.02, pos[2][1] + 0.02,
      pos[2][1] + 0.02]
ax.plot(lx, ly, color=COOL, lw=3.4, zorder=6, solid_capstyle="round")
ax.text(CX[1], by - 0.1, "cables to other trays", ha="center", va="top", fontsize=FS_S, color=INK2)
ax.plot([bx + 0.25, bx + 0.6], [by + bh + 0.22] * 2, color=COOL, lw=3.4)
ax.text(bx + 0.7, by + bh + 0.22, "liquid loop", ha="left", va="center", fontsize=FS_S, color=COOL)
numbers(1, "liquid-cooled", f"1 host per {I['chips_per_host']} chips")

# 3. rack: 64-chip cube, 4x4x4 3-D torus -------------------------------------------------------------------------------
title(2, f"Rack: {trays_per_rack} trays, {I['chips_per_rack']} chips")
d, ox, oy = 0.47, 0.27, 0.20
cx0 = CX[2] - 1.88                                  # cube left, clear of the panel rule; labels on its right
cy0 = YC - ((ny - 1) * d + (nz - 1) * oy) / 2 + 0.22


def P(i, j, k):
    return cx0 + i * d + k * ox, cy0 + j * d + k * oy


for k in reversed(range(nz)):                       # back layers first
    alpha_c = "#b9b7ae" if k else INK2
    lw_c = 1.1 if k else 1.8
    for i in range(nx):
        for j in range(ny):
            x, y = P(i, j, k)
            if i < nx - 1:
                ax.plot([x, P(i + 1, j, k)[0]], [y, y], color=alpha_c, lw=lw_c, zorder=2 + (nz - k))
            if j < ny - 1:
                ax.plot([x, x], [y, P(i, j + 1, k)[1]], color=alpha_c, lw=lw_c, zorder=2 + (nz - k))
            if k < nz - 1:
                x2, y2 = P(i, j, k + 1)
                ax.plot([x, x2], [y, y2], color="#b9b7ae", lw=1.0, zorder=2 + (nz - k))
            s = 0.17 if k == 0 else 0.13
            fc = V if k == 0 else "#e2efed"
            box(x - s / 2, y - s / 2, s, s, fc, V_E if k == 0 else "#8fb9b5", lw=1.0, z=3 + (nz - k))
# wrap-around stubs on the front face (dashed: they leave the cube as optical links and close through the OCS)
for j in range(ny):
    for (i, dx) in ((0, -0.3), (nx - 1, 0.3)):
        x, y = P(i, j, 0)
        if dx < 0:
            ax.plot([x, x + dx], [y, y], color=INK2, lw=1.8, ls=(0, (1.6, 1.6)), zorder=8)
            ax.plot([x + dx], [y], marker="o", ms=6, mfc=SURFACE, mec=INK2, mew=1.8, zorder=9)
for i in range(nx):
    x, y = P(i, 0, 0)
    ax.plot([x, x], [y, y - 0.3], color=INK2, lw=1.8, ls=(0, (1.6, 1.6)), zorder=8)
    ax.plot([x], [y - 0.3], marker="o", ms=6, mfc=SURFACE, mec=INK2, mew=1.8, zorder=9)
xr = P(nx - 1, ny - 1, nz - 1)[0]
ax.text(xr + 0.2, YC + 0.75, f"{nx}×{ny}×{nz}\n3-D torus", ha="left", va="center", fontsize=FS_L, color=INK,
        linespacing=1.05)
ax.text(xr + 0.2, YC - 0.1, f"{I['ici_links']} neighbours\nper chip", ha="left", va="center", fontsize=FS_L,
        color=INK2, linespacing=1.05)
ax.plot([cx0 - 0.3, cx0 - 0.08], [cy0 - 0.7] * 2, color=INK2, lw=1.8, ls=(0, (1.6, 1.6)), clip_on=False)
ax.plot([cx0 - 0.08], [cy0 - 0.7], marker="o", ms=7, mfc=SURFACE, mec=INK2, mew=2, clip_on=False)
ax.text(cx0 + 0.1, cy0 - 0.7, "wrap-around link, closed\nby an optical circuit switch", ha="left", va="center",
        fontsize=FS_S, color=INK2, linespacing=1.0)
numbers(2, f"{I['ici_links']} links, {I['scaleup_tbs']} TB/s both ways",
        "copper; wrap-around optical")

# 4. pod: 144 cubes on optical circuit switches -----------------------------------------------------------------------
title(3, f"Pod: {I['chips_per_pod']:,} chips")


def cube_icon(x, y, s=0.38):
    o = s * 0.42
    ax.add_patch(plt.Polygon([(x, y + s), (x + o, y + s + o * 0.7), (x + s + o, y + s + o * 0.7), (x + s, y + s)],
                             fc=V_L, ec=V_E, lw=1.2, zorder=4))
    ax.add_patch(plt.Polygon([(x + s, y), (x + s + o, y + o * 0.7), (x + s + o, y + s + o * 0.7), (x + s, y + s)],
                             fc="#9fcbc6", ec=V_E, lw=1.2, zorder=4))
    box(x, y, s, s, V, V_E, lw=1.2, z=4)


ocs_y, ocs_h = YC - 0.2, 0.42
xs = [CX[3] - 1.55 + i * 0.68 for i in range(4)]
box(xs[0] - 0.2, ocs_y, xs[-1] - xs[0] + 0.98, ocs_h, LIGHT, INK2, lw=1.6, z=3, r=0.06)
ax.text((xs[0] + xs[-1] + 0.58) / 2, ocs_y + ocs_h / 2, "optical circuit switches", ha="center", va="center",
        fontsize=FS_S, color=INK, zorder=5)
CS = 0.38
for x in xs:
    for (yb, y_from, y_to) in ((ocs_y + ocs_h + 0.42, ocs_y + ocs_h + 0.42, ocs_y + ocs_h),     # row above
                               (ocs_y - 0.42 - CS, ocs_y - 0.42, ocs_y)):                       # row below
        ax.plot([x + CS / 2] * 2, [y_from, y_to], color="#6f6d66", lw=1.6, ls=(0, (3, 2)), zorder=2)
        cube_icon(x, yb, CS)
ax.text(xs[-1] + 0.88, YC + 0.0, "…", ha="left", va="center", fontsize=30, color=INK2)
ax.text(CX[3] - 0.2, ocs_y - 0.42 - CS - 0.2, f"{cubes} cubes × {I['chips_per_rack']} chips", ha="center", va="top",
        fontsize=FS_S, color=INK2)
numbers(3, f"{I['pod_hbm_pb']} PB of HBM in one pod", f"~{I['power_w'] / 1e3:.1f} kW per chip incl. hosts")

save(fig, "para_ironwood", tight=False)
