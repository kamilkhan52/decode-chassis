"""para_fabric.png: what the B300's NVLink switch buys, and why our nine big chips can do without one (paradigm section).

Left: the HGX B300's eight GPUs on NVLink switch chips: any GPU reaches any other in one hop at 900 GB/s per GPU each
way (data/specs.yaml gpu_systems.hgx_b300.nvlink_per_gpu_tbs, 1.8 TB/s both ways) [vendor spec].
Right: our nine chips as a 3x3 torus (the evaluator's direct fabric, model/fabric.py, for the HBM3E design of
results/EXP43/v57_refine.json): 64 SerDes lanes per chip, 4 neighbours, 16 lanes per link, 12.5 GB/s per lane each way;
expert-shuffle limits from model/fabric.py Fabric.collective for one model copy over all 9 chips (DeepSeek-R1's layout)
and for three copies of 3 chips (Qwen3's layout with speculative decoding). The layouts (attention never split over chips,
attn_tp 1; expert width 9 or 3) are read from results/EXP68/analysis.json designs.hbm3e.cases.<case>.combos['-'].ev
[model]. The HBM4 9 x 6 design has the same fabric (asserted).
Run: python3 -B deck_figs/para_fabric.py
"""
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from fam_e_common import close, load
from para_ours import b300, box, ours
from style import (HBM, HBM_L, INK, INK2, LIGHT, ORANGE, RED, SURFACE, apply, plt, save)

O, G = ours(), b300()
h, h4 = O["hbm3e"], O["hbm4"]
F = h["fabric"]
assert F == h4["fabric"]                                       # same torus for both HBM designs
assert (F.kind, F.shape, F.max_degree, F.lanes_per_link, F.links) == ("torus2d", (3, 3), 4, 16, 18)
LANE = F.lane_bytes_s / 1e9
close(LANE, h["lane_gbs"], 1e-9, "lane GB/s")
LINK = F.lanes_per_link * LANE                                 # 200 GB/s per link each way
CHIP = h["lanes"] * LANE                                       # 800 GB/s per chip each way
close(CHIP, F.max_degree * LINK, 1e-9, "4 links x 200 = 800")
C9, C3 = F.collective(9, 1), F.collective(3, 1)
SH9, SH3 = C9.shuffle_bytes_s / 1e9, C3.shuffle_bytes_s / 1e9
assert (C9.diameter, C3.diameter) == (2, 1)
X = load("EXP68/analysis.json")["designs"]["hbm3e"]
close(X["bw_tbs"], h["box_tbs"], 0.01, "EXP68 HBM3E is the 9 x 8 design")
for case, width in (("r1", 9), ("qwen3_coding", 3), ("qwen3_chat", 3)):
    ev = X["cases"][case]["combos"]["-"]["ev"]
    assert ev["attn_tp"] == 1 and ev["dpattn"] and ev["width"] == width and ev["ep"] == width, (case, ev)
# lead text: link bandwidth per byte would buy x1.02, eight chips on a switch instead of nine on a torus x1.33
# (EXP68 Shapley factors B and E, HBM3E, Qwen3-235B coding, speculation on both sides)
fq = X["cases"]["qwen3_coding"]["factor"]
assert f"{fq['B']:.2f}" == "1.02" and f"{fq['E']:.2f}" == "1.33", fq
close(SH3, 2 * LINK, 1e-6, "a 3-chip row (a ring of 3) uses 2 of its 4 links")
close(C3.reduce_bytes_s / 1e9, LINK, 1e-6, "reduce port")
fc, fr = X["cases"]["qwen3_chat"]["factor"]["E"], X["cases"]["r1"]["factor"]["E"]
assert (f"{fc:.2f}", f"{fr:.2f}") == ("1.49", "1.16"), (fc, fr)
# dense Llama-3.1-70B: attention split over 3 chips (attn_tp 3) in the evaluator's own layout for this design (v5.7 score;
# no result file stores the layout of the 9 x 8 design, so it is recomputed here with search/evaluator.py score)
from para_ours import E  # noqa: E402
lay = E.score(h["design"], include_layouts=True)["layouts"]
assert lay["llama31_70b_35"]["attn_tp"] == 3 and all(lay[k]["attn_tp"] == 1 for k in
                                                     ("deepseek_v3_35", "qwen3_235b_35", "deepseek_v32_35_128k"))
# r36: what dropping the switch saves. The same HBM3E box re-priced by the evaluator with a switched fabric (mid inputs; the
# switch-tray rule buys whole switch chips; per-lane price includes cables; the 13 % integrator markup is in the price):
# 32 lanes per chip (400 GB/s, about the torus's all-to-all limit) and 64 lanes (the torus's own lane count).
SW = {}
for L in (32, 64):
    bs, _ = E.build_design(dict(h["design"], fabric="switch", serdes_lanes=L), "mid")
    SW[L] = bs["price_usd"] - h["price"]
assert (round(SW[32] / 1e3), round(SW[64] / 1e3)) == (34, 151), SW
close(32 * LANE, SH3, 1e-6, "32 lanes = 400 GB/s")
# lone swap of the switch layout alone (not the Shapley share): x1.28 coding, x1.38 chat, x1.14 R1
ss = {c: X["cases"][c]["single_swaps"]["E"] for c in ("qwen3_coding", "qwen3_chat", "r1")}
assert (ss["qwen3_coding"], ss["qwen3_chat"], ss["r1"]) == (1.275, 1.378, 1.14), ss
print(f"switch adds ${SW[32]:,.0f} at 32 lanes, ${SW[64]:,.0f} at 64; lone swaps {ss}")
NV = G["nvlink_gbs_dir"]
print(f"lane {LANE} GB/s, link {LINK} GB/s, chip {CHIP} GB/s; shuffle 9 chips {SH9:.0f} GB/s (2 hops), "
      f"3 chips {SH3:.0f} GB/s (1 hop); B300 {NV:.0f} GB/s per GPU")

apply()
FW, FH = 17.0, 5.2
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, FW)
ax.set_ylim(0, FH)
ax.set_aspect("equal")
ax.axis("off")
EDGE_O, EDGE_H = "#b5481f", "#7a2a68"
FS_T, FS = 27, 22
GREY = "#898781"

# ---- left: B300 on NVSwitch chips ------------------------------------------------------------------------------------------
xc = 3.08
ax.text(xc, FH - 0.08, "HGX B300: a switch joins 8 GPUs", ha="center", va="top", fontsize=FS_T, color=INK,
        fontweight="bold")
ax.text(xc, FH - 0.58, "[vendor spec]", ha="center", va="top", fontsize=20, color=GREY)
n = G["gpus"] // 2
p, s = 1.22, 0.7
xs = [xc - (n - 1) * p / 2 + i * p for i in range(n)]
yt, yb, ysw = 3.72, 1.62, 2.67
for x in xs:
    for y in (yt, yb):
        ax.plot([x, x], [y, ysw], color=INK2, lw=2.2, zorder=2)
        box(ax, x - s / 2, y - s / 2, s, s, ORANGE, EDGE_O, lw=1.6, z=4)
box(ax, xs[0] - 0.5, ysw - 0.3, xs[-1] - xs[0] + 1.0, 0.6, LIGHT, INK2, lw=1.8, z=3, r=0.08)
ax.text(xc, ysw + 0.08, f"{G['nvswitch_chips']} NVSwitch chips", ha="center", va="center", fontsize=FS, color=INK,
        zorder=5)
for seg in (([xs[0], xs[0]], [yt - s / 2, ysw - 0.17]), ([xs[0], xs[-1]], [ysw - 0.17, ysw - 0.17]),
            ([xs[-1], xs[-1]], [ysw - 0.17, yb + s / 2])):
    ax.plot(*seg, color=EDGE_O, lw=6, zorder=4, solid_capstyle="butt")
ax.text(xc, 0.78, "any GPU to any GPU in one hop", ha="center", va="center", fontsize=FS + 1, color=INK)
ax.text(xc, 0.28, f"{NV:.0f} GB/s per GPU each way", ha="center", va="center", fontsize=FS + 1, color=EDGE_O,
        fontweight="bold")
ax.plot([6.15, 6.15], [0.15, FH - 0.15], color="#dcdad2", lw=1.5, zorder=0)

# ---- right: 3x3 torus -----------------------------------------------------------------------------------------------------
R, C = F.shape
p, s = 1.12, 0.74
gx0, gy0 = 7.0, 0.82                        # centre of the bottom-left chip
cx = lambda c: gx0 + c * p                  # noqa: E731
cy = lambda r: gy0 + (R - 1 - r) * p        # noqa: E731  (row 0 on top)
ax.text(11.55, FH - 0.08, "Our 9 chips: a 3×3 torus, no switch", ha="center", va="top", fontsize=FS_T, color=INK,
        fontweight="bold")
ax.text(cx(1), FH - 0.58, "[model]", ha="center", va="top", fontsize=20, color=GREY)
top = 0                                       # the highlighted 3-chip copy is the top row
for r in range(R):
    red = r == top
    for c in range(C - 1):
        ax.plot([cx(c), cx(c + 1)], [cy(r)] * 2, color=RED if red else INK2, lw=5 if red else 2.6, zorder=2)
    for c in range(C):
        if r < R - 1:
            ax.plot([cx(c)] * 2, [cy(r), cy(r + 1)], color=INK2, lw=2.6, zorder=2)
    for xa, xb in ((cx(0), cx(0) - 0.55), (cx(C - 1), cx(C - 1) + 0.55)):          # row wraps
        ax.plot([xa, xb], [cy(r)] * 2, color=RED if red else INK2, lw=5 if red else 2.6, zorder=2)
        ax.plot([xb], [cy(r)], marker="o", ms=9, mfc=SURFACE, mec=RED if red else INK2, mew=2.4, zorder=3)
for c in range(C):                                                                     # column wraps
    for ya, yb_ in ((cy(0), cy(0) + 0.52), (cy(R - 1), cy(R - 1) - 0.52)):
        ax.plot([cx(c)] * 2, [ya, yb_], color=INK2, lw=2.6, zorder=2)
        ax.plot([cx(c)], [yb_], marker="o", ms=9, mfc=SURFACE, mec=INK2, mew=2.4, zorder=3)
for r in range(R):
    for c in range(C):
        box(ax, cx(c) - s / 2, cy(r) - s / 2, s, s, HBM_L, EDGE_H, lw=1.6, z=4)          # HBM ring
        box(ax, cx(c) - 0.2, cy(r) - 0.2, 0.4, 0.4, HBM, EDGE_H, lw=1.2, z=5)             # logic
ax.add_patch(FancyBboxPatch((cx(0) - 0.7, cy(top) - 0.52), (C - 1) * p + 1.4, 1.04,
                            boxstyle="round,pad=0,rounding_size=0.15", facecolor="none", edgecolor=RED, lw=2.2,
                            ls=(0, (5, 3)), zorder=6))

# ---- text column -----------------------------------------------------------------------------------------------------------
tx = 10.38
lines = [
    (4.28, "DeepSeek-R1, Qwen3: each chip keeps its", HBM, True),
    (3.9, "attention group and KV cache in its HBM", HBM, True),
    (3.52, "(dense Llama-70B splits it over 3 chips)", HBM, False),
    (2.98, "Expert all-to-all limit per chip, each way:", RED, True),
    (2.6, f"Qwen3, 3 copies of 3 chips: {SH3:.0f} GB/s", INK, False),
    (2.24, "   one row each (top shown red); 2 of 4 links", INK2, False),
    (1.8, f"DeepSeek-R1, one copy on 9 chips: {SH9:.0f} GB/s", INK, False),
    (1.44, "   all 4 links, up to 2 hops", INK2, False),
    (0.95, f"{F.lanes_per_link}-lane link {LINK:.0f} GB/s, chip {CHIP:.0f} GB/s, each way", INK2, False),
    (0.55, "     link wraps round to the opposite edge", INK2, False),
]
for y, t, col, bold in lines:
    ax.text(tx, y, t, ha="left", va="center", fontsize=FS - 1 + (1 if bold else 0), color=col,
            fontweight="bold" if bold else "normal")

ax.plot([tx + 0.12], [0.55], marker="o", ms=9, mfc=SURFACE, mec=INK2, mew=2.4)

save(fig, "para_fabric", tight=False)
