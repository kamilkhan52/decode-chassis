"""para_b300.png: anatomy of the HGX B300 server, drawn top-down (paradigm section, 13 Dec 2026).

Left: the HGX baseboard, schematic and not to scale: 8 GPU packages (each two GPU dies plus 8 HBM3E stacks on an
interposer) in two rows of four, the 2 NVSwitch chips between them, and a link from every GPU to both switch chips.
Middle: the host side (CPUs, scale-out NICs) as blocks joined to the board over PCIe.
Right: a numbers card, per GPU and per server.

Every number is read from data/accelerators_public.yaml (keys b300_gpu.*, hgx_b300_server.*; facts and references in
docs/lit/L_custom_accelerator_paradigm.md); nothing is typed in. Derived values (36 GB per stack = 288 / 8, server
bandwidth 8 x 8.0 TB/s, server memory 8 x 288 GB, NVLink 18 x 100 GB/s) are recomputed and asserted against the file.
Run: python3 -B deck_figs/para_b300.py
"""
import yaml
from matplotlib.patches import FancyBboxPatch, Rectangle

from style import INK, INK2, MUTED, ORANGE, ORANGE_L, REPO, SURFACE, apply, plt, save

Y = yaml.safe_load((REPO / "data/accelerators_public.yaml").read_text())
G, S = Y["b300_gpu"], Y["hgx_b300_server"]


def v(d, k):
    return d[k]["value"]


N_GPU, N_SW = v(S, "gpus"), v(S, "nvswitch_chips")
DIES, STACKS = v(G, "compute_dies"), v(G, "hbm_stacks")
GB, TBS = v(G, "hbm_gb"), v(G, "hbm_tbs")
FP8, FP4 = v(G, "fp8_pflops"), v(G, "fp4_pflops")
NVL, LINKS, LINK_GBS = v(G, "scaleup_tbs"), v(G, "scaleup_links"), v(G, "scaleup_link_gbs")
DIE_LINK = v(G, "die_link_tbs")
W_GPU = v(G, "power_w")
TB_BOX, TBS_BOX = v(S, "hbm_tb_total"), v(S, "hbm_tbs_total")
KW, U, PRICE = v(S, "power_kw"), v(S, "height_u"), v(S, "price_usd")
CPUS, NICS = v(S, "host_cpus"), v(S, "nics")

# --- checks: the drawing and the card must agree with the file ---------------------------------------------------------
assert (N_GPU, N_SW, DIES, STACKS) == (8, 2, 2, 8)
STACK_GB = GB / STACKS
assert STACK_GB == 36.0, STACK_GB                                   # 12-high, 24 Gb dies (note section 5 item 2)
assert abs(N_GPU * TBS - TBS_BOX) < 1e-9                            # 64 TB/s [derived]
assert abs(N_GPU * GB / 1000 - TB_BOX) < 0.01                       # 2.304 TB -> 2.3 TB
assert abs(LINKS * LINK_GBS / 1000 - NVL) < 1e-9                    # 18 x 100 GB/s = 1.8 TB/s both ways
NVL_EACH = NVL * 1000 / 2                                          # 900 GB/s each way (round-34 rule 1)
cpu_n, cpu_name = CPUS.split(" x ")
nic_n, nic_rest = NICS.split(" x ")
nic_name, nic_speed = nic_rest.split(", ")
print(f"B300: {N_GPU} GPUs x ({DIES} dies, {STACKS} x {STACK_GB:.0f} GB = {GB} GB, {TBS} TB/s, FP8 {FP8} FP4 {FP4} PF, "
      f"NVLink {LINKS} x {LINK_GBS} GB/s = {NVL} TB/s, {W_GPU} W); server {TB_BOX} TB, {TBS_BOX} TB/s, {KW} kW, {U}U, "
      f"${PRICE / 1e3:.0f}k")

apply()
FW, FH = 17.0, 5.8
Y0 = -0.3                                            # extra row at the bottom for the "schematic" mark
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, FW)
ax.set_ylim(Y0, FH + Y0)
ax.set_aspect("equal")
ax.axis("off")

EDGE_O = "#b5481f"          # GPU outline (same as para_shapes)
SW_FC, SW_EC = "#c9c8bf", INK2
BOARD = "#ebeae4"
LINK = "#c86a43"


def box(x, y, w, h, fc, ec, lw=1.5, z=2, r=0.0):
    if r:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", facecolor=fc,
                                    edgecolor=ec, lw=lw, zorder=z))
    else:
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, lw=lw, zorder=z))


# --- server outline and baseboard ---------------------------------------------------------------------------------------
BX0, BX1, BY0, BY1 = 0.2, 7.5, 0.72, 4.98          # baseboard
box(0.05, 0.58, 11.15, 4.49, "#f3f2ed", "#bdbbb2", lw=1.5, z=0, r=0.12)   # r37 visual A m3: frame top 0.06 lower
box(BX0, BY0, BX1 - BX0, BY1 - BY0, BOARD, "#a9a79e", lw=1.5, z=1, r=0.06)
ax.text(BX0, FH + Y0 - 0.04, f"HGX baseboard: {N_GPU} GPUs, {N_SW} NVSwitch chips", ha="left", va="top", fontsize=24,
        color=INK, fontweight="bold")
ax.text(8.17, FH + Y0 - 0.04, "Host side", ha="left", va="top", fontsize=24, color=INK, fontweight="bold")

# --- GPU packages -------------------------------------------------------------------------------------------------------
PW, PH = 1.62, 1.22                                  # package (interposer) outline
XC = [BX0 + 0.95 + i * 1.82 for i in range(4)]
YT, YB = 4.12, 1.56                                  # row centres
SH = 0.27                                            # stack height


def gpu(xc, yc):
    x0, y0 = xc - PW / 2, yc - PH / 2
    box(x0, y0, PW, PH, "#f7e9e0", EDGE_O, lw=1.6, z=3)
    m = 0.06
    sw = (PW - 2 * m - 3 * 0.05) / 4                 # four stacks across, two per die
    for j in range(4):
        sx = x0 + m + j * (sw + 0.05)
        for sy in (y0 + PH - m - SH, y0 + m):
            box(sx, sy, sw, SH, ORANGE_L, EDGE_O, lw=1.1, z=4)
    dy0, dh = y0 + m + SH + 0.05, PH - 2 * (m + SH + 0.05)
    box(x0 + m, dy0, PW - 2 * m, dh, ORANGE, EDGE_O, lw=1.2, z=4)
    ax.plot([xc, xc], [dy0 + 0.04, dy0 + dh - 0.04], color="white", lw=2.2, ls=(0, (2, 2)), zorder=5)
    return x0, y0


SWW, SWH, SWY = 1.75, 0.52, 2.84 - 0.26
SWX = [BX0 + 1.9, BX0 + 4.75]
for xc in XC:
    for yc, top in ((YT, True), (YB, False)):
        for k, sx in enumerate(SWX):
            x_gpu = xc + (-0.3 if k == 0 else 0.3)
            y_gpu = yc - PH / 2 if top else yc + PH / 2
            x_sw = sx + SWW * (0.15 + 0.7 * XC.index(xc) / 3)
            y_sw = SWY + SWH if top else SWY
            ax.plot([x_gpu, x_sw], [y_gpu, y_sw], color=LINK, lw=1.8, alpha=0.9, zorder=2)
        gpu(xc, yc)
for sx in SWX:
    box(sx, SWY, SWW, SWH, SW_FC, SW_EC, lw=1.8, z=3, r=0.05)
    ax.text(sx + SWW / 2, SWY + SWH / 2, "NVSwitch", ha="center", va="center", fontsize=21, color=INK, zorder=6)
ax.text(BX0, -0.1, "Drawing schematic, not to scale", ha="left", va="center", fontsize=19, color=INK2)
ax.text(BX0, 0.3, f"{LINKS} NVLink links per GPU: {NVL_EACH:.0f} GB/s each way ({NVL} TB/s both ways)",
        ha="left", va="center", fontsize=20, color=EDGE_O)

# --- host side ----------------------------------------------------------------------------------------------------------
HX0, HW = 8.17, 2.9
box(HX0, 3.9, HW, 0.95, "white", INK2, lw=1.6, z=3, r=0.06)
ax.text(HX0 + HW / 2, 4.375, f"{cpu_n} × {cpu_name.replace('Intel ', '')}\nhost CPUs", ha="center", va="center",
        fontsize=21, color=INK, linespacing=1.15, zorder=6)
box(HX0, 2.55, HW, 0.95, "white", INK2, lw=1.6, z=3, r=0.06)
ax.text(HX0 + HW / 2, 3.025, f"{nic_n} × {nic_name}\nNICs, {nic_speed} each", ha="center", va="center", fontsize=21,
        color=INK, linespacing=1.15, zorder=6)
for y in (4.375, 3.025):
    ax.plot([BX1, HX0], [y, y], color=INK2, lw=2.2, zorder=2)
ax.text((BX1 + HX0) / 2 - 0.02, 4.43, "PCIe", ha="center", va="bottom", fontsize=18, color=INK2)
ax.text((BX1 + HX0) / 2 - 0.02, 3.08, "PCIe", ha="center", va="bottom", fontsize=18, color=INK2)
ax.annotate("", xy=(HX0 + HW / 2, 1.98), xytext=(HX0 + HW / 2, 2.55),
            arrowprops=dict(arrowstyle="-|>", color=INK2, lw=2.2, mutation_scale=22))
ax.text(HX0 + HW / 2, 1.9, "to other servers", ha="center", va="top", fontsize=20, color=INK2)

# key
KX = 8.1
for i, (fc, ec, lab) in enumerate(((ORANGE, EDGE_O, f"GPU die, {DIES} per GPU"),
                                   (ORANGE_L, EDGE_O, f"HBM3E stack {STACK_GB:.0f} GB"))):
    y = 1.17 - i * 0.4
    box(KX, y - 0.12, 0.36, 0.24, fc, ec, lw=1.2, z=3)
    ax.text(KX + 0.48, y, lab, ha="left", va="center", fontsize=19, color=INK2)

# --- numbers card -------------------------------------------------------------------------------------------------------
CX0, CX1, CY0, CY1 = 11.4, 16.95, -0.25, 5.42
box(CX0, CY0, CX1 - CX0, CY1 - CY0, "white", "#e3e1da", lw=1.2, z=1, r=0.1)
ax.add_patch(Rectangle((CX0 + 0.02, CY1 - 0.07), CX1 - CX0 - 0.04, 0.07, facecolor=ORANGE, edgecolor="none", zorder=2))


DY = 0.335


def rows(y, head, items, dy=0.405):
    ax.text(CX0 + 0.25, y, head, ha="left", va="center", fontsize=22, color=EDGE_O, fontweight="bold")
    for i, (lab, val) in enumerate(items, 1):
        yy = y - i * dy
        ax.text(CX0 + 0.25, yy, lab, ha="left", va="center", fontsize=20, color=INK2)
        ax.text(CX1 - 0.25, yy, val, ha="right", va="center", fontsize=22, color=INK, fontweight="bold")
    return y - len(items) * dy


y = rows(5.02, "Per GPU  [vendor spec]", [
    ("Memory", f"{GB} GB {v(G, 'hbm_gen')}"),
    ("Memory bandwidth", f"{TBS:.1f} TB/s"),
    ("Dense FP8 · FP4", f"{FP8:g} · {FP4:g} PF"),
    ("NVLink, each way", f"{NVL_EACH:.0f} GB/s"),
    ("NVLink, both ways", f"{NVL} TB/s"),
    ("Power", f"{W_GPU:,} W"),
], dy=DY)
ax.text(CX0 + 0.25, y - 0.3, "FLOPS: HGX table ÷ 8 GPUs [derived]", ha="left", va="center", fontsize=18, color=INK2)
y -= 0.3
ax.plot([CX0 + 0.25, CX1 - 0.25], [y - 0.2, y - 0.2], color="#e3e1da", lw=1.5)
y = rows(y - 0.43, f"Per server: {N_GPU} GPUs  [vendor spec]", [
    (f"Memory ({N_GPU} × {GB} GB)", f"{TB_BOX} TB"),
    (f"Bandwidth ({N_GPU} × {TBS:.1f} TB/s)", f"{TBS_BOX} TB/s"),
    ("Power · height", f"{KW} kW · {U}U"),
], dy=DY)
ax.text(CX0 + 0.25, y - 0.3, "power, height: DGX B300 rating", ha="left", va="center", fontsize=18, color=INK2)
y -= 0.3
ax.plot([CX0 + 0.25, CX1 - 0.25], [y - 0.2, y - 0.2], color="#e3e1da", lw=1.5)
yp = y - 0.45
ax.text(CX0 + 0.25, yp, "Price  [estimate]", ha="left", va="center", fontsize=20, color=INK2)
ax.text(CX1 - 0.25, yp, f"${PRICE / 1e3:.0f}k", ha="right", va="center", fontsize=22, color=INK, fontweight="bold")
ax.text(CX0 + 0.25, yp - 0.3, "project estimate, server only", ha="left", va="center", fontsize=18, color=INK2)
ax.text(CX0 + 0.25, yp - 0.58, "(no rack network or storage)", ha="left", va="center", fontsize=18, color=INK2)

save(fig, "para_b300", tight=False)
