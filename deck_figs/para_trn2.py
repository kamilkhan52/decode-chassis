"""para_trn2.png: AWS Trainium2 drawn at three levels (paradigm section, 13 Dec 2026; round-34 fixes applied).

  1. the chip: two compute dies and four HBM stacks on one package (schematic, not to scale; die and stack count are
     SemiAnalysis estimates, AWS publishes neither); one leader label for the HBM stacks;
  2. the Trn2 server: 16 chips wired directly as a 4x4 2-D torus; wrap links drawn as short stubs ending in a small
     circle (the para_shapes / para_fabric / fabric_explainer convention: "link wraps round to the opposite edge");
  3. the Trn2 UltraServer: four servers stacked, the chips at the same position in each server joined in a ring,
     making a 4x4x4 torus of 64 chips; the ring's wrap is drawn with the same stub-and-circle mark.
Trainium chips are drawn in teal-grey (another vendor's chip: not the chassis blue, not the GPU orange).

Units (round-34 rule 4): memory in decimal GB/TB; AWS's GiB figures are converted here (x 2^30 / 1e9) and the GiB value
is kept in brackets once. Link figures say their direction (rule 1): AWS's 1.28 TB/s per chip is both ways (it
reconciles with SemiAnalysis's 640 GB/s one way, note section 5 item 5); the 1,024 GiB/s in-server and 256 GiB/s
between-server parts are not shown on the face: in decimal units they sum to 1.37 TB/s, more than the stated
total (AWS mixes units), so the slide prints only the 1.28 TB/s total (round 35, item 12) and the notes explain.

Every number is read from data/accelerators_public.yaml (keys trainium2.*, chips_to_match_one_hgx_b300_bandwidth,
hgx_b300_server.hbm_tbs_total; facts and references in docs/lit/L_custom_accelerator_paradigm.md); nothing is typed
in. Server and UltraServer totals are derived here (chips x per-chip value) and asserted.
Run: python3 -B deck_figs/para_trn2.py
"""
import yaml
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

from style import INK, INK2, REPO, apply, plt, save

Y = yaml.safe_load((REPO / "data/accelerators_public.yaml").read_text())
T = Y["trainium2"]
GIB2GB = 2 ** 30 / 1e9


def v(k):
    return T[k]["value"]


DIES, STACKS, STACK_GIB = v("compute_dies"), v("hbm_stacks"), v("hbm_stack_gb")
GIB, TBS, FP8, SRAM_MB, W = v("hbm_gib"), v("hbm_tbs"), v("fp8_pflops"), v("sram_mb"), v("power_w")
LINK, L_IN, L_OUT = v("scaleup_tbs"), v("scaleup_intra_gibs"), v("scaleup_inter_gibs")
NS, NU, NSRV = v("chips_per_server"), v("chips_per_domain"), v("servers_per_ultraserver")
assert (DIES, STACKS, NS, NU, NSRV) == (2, 4, 16, 64, 4) and NS * NSRV == NU
assert T["topology"]["value"].startswith("4x4 2-D torus")
assert STACKS * STACK_GIB == GIB          # 8-high x 24 Gb dies = 24 GiB per stack; 4 x 24 GiB = the vendor 96 GiB
GB = GIB * GIB2GB                          # 103.1 GB
assert round(GB) == v("hbm_gb")
STACK_GB = STACK_GIB * GIB2GB              # 25.8 GB
SRAM_MIB = v("sram_mib")
assert round(SRAM_MIB * 2 ** 20 / 1e6) == SRAM_MB
L_IN_TBS, L_OUT_GBS = L_IN * GIB2GB / 1e3, L_OUT * GIB2GB          # 1.10 TB/s, 275 GB/s
srv_tb, srv_tbs = NS * GB / 1e3, NS * TBS                          # [derived]
ult_tb, ult_tbs = NU * GB / 1e3, NU * TBS
B300_TBS = Y["hgx_b300_server"]["hbm_tbs_total"]["value"]
match = B300_TBS / TBS
assert abs(match - Y["chips_to_match_one_hgx_b300_bandwidth"]["trainium2"]) < 0.05
print(f"Trn2 chip {DIES} dies, {STACKS} x {STACK_GB:.1f} GB, {GB:.1f} GB ({GIB} GiB), {TBS} TB/s, {FP8} PF FP8, "
      f"{SRAM_MB} MB SRAM, ~{W} W, links {LINK} TB/s both ways ({L_IN_TBS:.2f} TB/s in + {L_OUT_GBS:.0f} GB/s across); "
      f"server {NS}: {srv_tb:.2f} TB {srv_tbs:.1f} TB/s; UltraServer {NU}: {ult_tb:.2f} TB {ult_tbs:.1f} TB/s; "
      f"{match:.1f} chips = one HGX B300's {B300_TBS} TB/s")

apply()
FW, FH = 17.0, 5.0
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, FW)
ax.set_ylim(0, FH)
ax.set_aspect("equal")
ax.axis("off")

CHIP, CHIP_E = "#5f9c97", "#2d6763"        # Trainium2 chip (teal-grey)
DIE, STK = "#4f8a85", "#cfe3e0"
PKG = "#eef3f2"
FS_T, FS_C = 25, 20
COLS = [(0.0, 4.95), (4.95, 10.55), (10.55, 17.0)]
CAP_Y = (0.95, 0.55, 0.15)


def title(i, text):
    x0, x1 = COLS[i]
    ax.text((x0 + x1) / 2, FH - 0.04, text, ha="center", va="top", fontsize=FS_T, color=INK, fontweight="bold")


def caption(i, lines):
    x0, x1 = COLS[i]
    for k, t in enumerate(lines):
        if t is None:
            continue
        ax.text((x0 + x1) / 2, CAP_Y[k], t, ha="center", va="center", fontsize=FS_C,
                color=CHIP_E if k == 0 else INK2, fontweight="bold" if k == 0 else None)


def box(x, y, w, h, fc, ec, lw=1.5, z=2, r=0.0):
    if r:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", facecolor=fc,
                                    edgecolor=ec, lw=lw, zorder=z))
    else:
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, lw=lw, zorder=z))


def stub(p, q, color=INK2, lw=2.2, ms=8, z=1):
    """A wrap link: a short stub from chip p to q, ending in a small open circle."""
    ax.plot([p[0], q[0]], [p[1], q[1]], color=color, lw=lw, zorder=z)
    ax.plot([q[0]], [q[1]], marker="o", ms=ms, mfc="#FBFBF8", mec=color, mew=2.2, zorder=z + 1)


for xs in (COLS[0][1], COLS[1][1]):
    ax.plot([xs, xs], [0.05, FH - 0.5], color="#dcdad2", lw=1.5)

# 1. chip -----------------------------------------------------------------------------------------------------------------
title(0, "Trainium2 chip")
cx, cy = 2.47, 2.72
PW, PH = 3.3, 2.05
box(cx - PW / 2, cy - PH / 2, PW, PH, PKG, CHIP_E, lw=1.8, z=1, r=0.06)
dw, dh, sw, sh, g = 0.9, 1.7, 0.58, 0.78, 0.1
stack_tl = None
for k in (-1, 1):                                            # two compute dies, centre
    x = cx + (0.05 if k > 0 else -0.05 - dw)
    box(x, cy - dh / 2, dw, dh, DIE, CHIP_E, lw=1.4, z=3)
    ax.text(x + dw / 2, cy, "die", ha="center", va="center", fontsize=20, color="white", zorder=5)
    for j in (-1, 1):                                        # two HBM stacks on each outer edge
        sx = cx + k * (0.05 + dw + g) - (sw if k < 0 else 0)
        sy = cy + (g / 2 if j > 0 else -g / 2 - sh)
        box(sx, sy, sw, sh, STK, CHIP_E, lw=1.2, z=3)
        if k < 0 and j > 0:
            stack_tl = (sx + sw / 2, sy + sh * 0.8)
# one leader label for the stacks
lx, ly = cx - PW / 2 + 0.05, cy + PH / 2 + 0.33
ax.text(lx, ly, f"HBM stack, ~{STACK_GB:.0f} GB (est.)", ha="left", va="center", fontsize=19, color=INK2, zorder=6)
ax.plot([lx + 0.15, stack_tl[0]], [ly - 0.15, stack_tl[1]], color=INK2, lw=1.3, zorder=6)
ax.text(cx, cy - PH / 2 - 0.12, f"{DIES} dies (est.) · schematic, not to scale", ha="center", va="top", fontsize=19,
        color=INK2)
caption(0, [f"{GB:.0f} GB ({GIB} GiB) · {TBS} TB/s", f"{FP8:.1f} PF FP8 · {SRAM_MB} MB SRAM", f"~{W} W (est.)"])

# 2. 16-chip server: 4x4 torus, wrap links as stubs ----------------------------------------------------------------------
title(1, f"Server: {NS} chips, 4×4 torus")
SP, CS, ST = 0.74, 0.38, 0.42
gx0, gy0 = 7.75 - 1.5 * SP, 2.85 - 1.5 * SP
P = lambda i, j: (gx0 + i * SP, gy0 + j * SP)               # noqa: E731
for j in range(4):
    for i in range(3):
        ax.plot(*zip(P(i, j), P(i + 1, j)), color=INK2, lw=2.4, zorder=1)
        ax.plot(*zip(P(j, i), P(j, i + 1)), color=INK2, lw=2.4, zorder=1)
for k in range(4):
    for (x, y), (dx, dy) in ((P(0, k), (-ST, 0)), (P(3, k), (ST, 0)), (P(k, 0), (0, -ST)), (P(k, 3), (0, ST))):
        stub((x, y), (x + dx, y + dy))
for i in range(4):
    for j in range(4):
        x, y = P(i, j)
        box(x - CS / 2, y - CS / 2, CS, CS, CHIP, CHIP_E, lw=1.5, z=4)
ax.text(P(3, 3)[0] + 0.62, P(3, 3)[1] + 0.05, "no\nswitch", ha="left", va="top", fontsize=19, color=INK2,
        linespacing=1.05)
caption(1, [f"links {LINK} TB/s per chip, both ways", None, f"{srv_tb:.1f} TB · {srv_tbs:.0f} TB/s per server"])
kx = (COLS[1][0] + COLS[1][1]) / 2 - 2.35                    # key: stub-and-circle mark
ax.plot([kx], [CAP_Y[1]], marker="o", ms=9, mfc="#FBFBF8", mec=INK2, mew=2.4)
ax.text(kx + 0.22, CAP_Y[1], "link wraps round to the opposite edge", ha="left", va="center", fontsize=FS_C,
        color=INK2)

# 3. UltraServer: 4 servers stacked, same-position chips in a ring --------------------------------------------------------
title(2, f"UltraServer: {NU} chips, 4×4×4")
DX, DXY, DY, LAY = 0.40, 0.27, 0.15, 0.66
ux0, uy0 = 12.25, 1.62
Q = lambda i, j, l: (ux0 + i * DX + j * DXY, uy0 + l * LAY + j * DY)   # noqa: E731
hl = (0, 0)                                                  # the ring drawn dark: front-left chip position
for l in range(NSRV):
    corners = [Q(-0.55, -0.6, l), Q(3.55, -0.6, l), Q(3.55, 3.6, l), Q(-0.55, 3.6, l)]
    ax.add_patch(Polygon(corners, closed=True, facecolor="#e6eeed", edgecolor="#9fb9b6", lw=1.3, zorder=2 + 3 * l))
    for a in range(4):
        for b in range(3):
            ax.plot(*zip(Q(b, a, l), Q(b + 1, a, l)), color="#7d9894", lw=1.0, zorder=2 + 3 * l)
            ax.plot(*zip(Q(a, b, l), Q(a, b + 1, l)), color="#7d9894", lw=1.0, zorder=2 + 3 * l)
    for i in range(4):
        for j in range(4):
            x, y = Q(i, j, l)
            ax.add_patch(Rectangle((x - 0.085, y - 0.065), 0.17, 0.13, facecolor=CHIP, edgecolor=CHIP_E, lw=0.9,
                                   zorder=3 + 3 * l))
    if l < NSRV - 1:                                         # vertical links between servers, every position
        for i in range(4):
            for j in range(4):
                dark = (i, j) == hl
                ax.plot(*zip(Q(i, j, l), Q(i, j, l + 1)), color=CHIP_E if dark else "#a9bdba",
                        lw=3.0 if dark else 1.0, zorder=4 + 3 * l)
    xr, yr = Q(3.55, 3.6, l)[0], Q(3.55, 1.5, l)[1]
    ax.text(xr + 0.1, yr, f"server {l + 1}", ha="left", va="center", fontsize=18, color=INK2)
# the ring wraps from server 4 back to server 1: stub-and-circle marks below server 1 and above server 4
p_top, p_bot = Q(*hl, NSRV - 1), Q(*hl, 0)
stub(p_bot, (p_bot[0], p_bot[1] - 0.3), color=CHIP_E, lw=3.0, z=30)
stub(p_top, (p_top[0], p_top[1] + 0.3), color=CHIP_E, lw=3.0, z=30)
ax.text(p_bot[0] - 0.45, (p_bot[1] + p_top[1]) / 2, "ring", ha="right", va="center", fontsize=19, color=CHIP_E,
        fontweight="bold")
caption(2, ["same-position chips form a ring", f"{NSRV} servers × {NS} chips; ring links wrap round",
            f"{ult_tb:.1f} TB · {ult_tbs:.0f} TB/s per UltraServer"])

save(fig, "para_trn2", tight=False)
