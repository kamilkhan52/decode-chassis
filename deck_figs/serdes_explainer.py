"""Explainer figures: serial (SerDes) versus parallel memory attach (deck slides serdes_explainer, serdes_explainer2).

Kamil's comment on slide 28 (6 Dec 2026) asked how serial links compare in bandwidth per area and why CXL still lost in
experiment 23 (EXP23). Three PNGs, all numbers read from repo files (read-only):

fig_serdes_layout.png   drawn diagram: the compute die's edge "unrolled" to scale (mm) for the EXP23 direct-DDR5 chip
                        and the Gen6 CXL chip, with the allowed edge of an 800 mm^2 die; wires, controllers and DIMMs
                        are schematic (counts from the files, distances not to scale).
fig_serdes_density.png  peak read bandwidth per mm of die edge and per mm^2 of PHY area, per interface (bars, one
                        quantity per axis).
fig_serdes_waterfall.png  EXP23, DeepSeek-R1 8k at 35 tok/s per user: tokens/s per $1M of four-year cost, direct DDR5 ->
                        Gen6 CXL, step by step; plus per-chip panels (edge used, die area, read bandwidth, memory-path W).

Sources
- results/EXP23/comparison.json (pairs.*: nominal_dram_gbs_per_chip, memory_edge_mm_per_chip, edge_mm_per_chip,
  allowed_edge_mm_per_chip, die_mm2, port.*, parts, price_usd, power_w, four_year_usd, workloads.*.tok_s,
  attained_gbs_per_chip, value_vs_ddr5).
- data/serial_memory_attach.yaml (Gen5/Gen6 host PHY mm2 per lane and protocol mm2, mid).
- data/chassis_inputs_v3.yaml (memory phy_mm2 and io_pj_per_bit mid; fabric lane_gbs, serdes shoreline and area mid;
  silicon fp8_w_per_tflops mid for the per-chip power split).
- data/tech_envelope.yaml interfaces: d2d_shoreline_standard_package typical (Tb/s/mm, both directions),
  hbm3e_pin_rate typical, hbm_phy_shoreline_mm typical, hbm_host_phy_area low (= HBM3E 1024-bit, per its note).
- search/device.py X16_WIDTH_MM and UCIE_S_DEPTH_MM (UCIe-S x16 module footprint, UCIe 1.1 Table 5-1) for UCIe area.
Textbook constants used only for the drawn diagram: a serial lane is one differential pair (2 wires) per direction;
DDR5 RDIMM channel = 64 data + 16 ECC bits (chassis_inputs_v3 ddr5_rdimm: unit_gbs 51.2 = 64 bits x 6.4 Gb/s; phy_mm2 note "per 80-bit channel").
"""
import json
import math

import yaml
from matplotlib.patches import FancyBboxPatch, Rectangle

from style import (BLUE, BLUE_L, GRID, INK, INK2, LIGHT, MUTED, ORANGE, RED, REPO, SURFACE, apply, plt, save)

apply()
D = json.loads((REPO / "results/EXP23/comparison.json").read_text())
P = D["pairs"]
CI = yaml.safe_load((REPO / "data/chassis_inputs_v3.yaml").read_text())
SA = yaml.safe_load((REPO / "data/serial_memory_attach.yaml").read_text())["profiles"]
ENV = {e["name"]: e for e in yaml.safe_load((REPO / "data/tech_envelope.yaml").read_text())["interfaces"]}
dev_src = (REPO / "search/device.py").read_text()
X16_WIDTH_MM = float(dev_src.split("X16_WIDTH_MM = ")[1].split()[0])
UCIE_S_DEPTH_MM = float(dev_src.split("UCIE_S_DEPTH_MM = ")[1].split()[0])

ddr, g6 = P["direct_ddr5"], P["cxl_gen6"]
for k in P:
    assert (P[k]["capacity_gb"], P[k]["fp8_tflops"], P[k]["fabric_lanes"]) == (1536, 960, 128), k


# ---------------------------------------------------------------- interface density table (read direction, peak)
def mem_row(key, mem):
    r = P[key]
    units = r["design"]["units"]
    gbs_unit = r["nominal_dram_gbs_per_chip"] / units
    return gbs_unit / (r["memory_edge_mm_per_chip"] / units), gbs_unit / CI["memory"][mem]["phy_mm2"]["mid"]


def cxl_row(key):
    port, prof = P[key]["port"], SA[key]
    per_edge = port["raw_tbps_per_mm"] * 1000 / 8                       # GB/s per mm, one direction, raw
    area = prof["lanes_per_endpoint"] * prof["host_phy_mm2_per_lane"]["mid"] + prof["host_protocol_mm2"]["mid"]
    return per_edge, port["raw_gbs_per_endpoint"] / area


F = CI["fabric"]
ucie_tbps = ENV["d2d_shoreline_standard_package"]["typical"]              # Tb/s per mm, both directions
ucie_edge = ucie_tbps * 1000 / 8 / 2                                       # GB/s per mm, one direction
ucie_area = ucie_edge * X16_WIDTH_MM / (X16_WIDTH_MM * UCIE_S_DEPTH_MM)    # same module, per mm^2
hbm_stack = ENV["hbm3e_pin_rate"]["typical"] * 1024 / 8                   # GB/s per 1024-bit HBM3E stack
hbm_edge = hbm_stack / ENV["hbm_phy_shoreline_mm"]["typical"]
hbm_area = hbm_stack / ENV["hbm_host_phy_area"]["low"]                    # 11 mm^2 = HBM3E per the entry's note

ROWS = [  # label, (GB/s per mm edge, GB/s per mm^2), colour, kind
    ("DDR5 channel", mem_row("direct_ddr5", "ddr5_rdimm"), INK2, "par"),
    ("LPDDR5X x16", mem_row("direct_lpddr5x", "lpddr5x"), LIGHT, "par"),
    ("GDDR7 x32", mem_row("direct_gddr7", "gddr7"), LIGHT, "par"),
    ("CXL Gen5 x16", cxl_row("cxl_gen5"), BLUE_L, "ser"),
    ("CXL Gen6 x16", cxl_row("cxl_gen6"), BLUE, "ser"),
    ("112G SerDes lane", (F["lane_gbs"] / F["serdes_shoreline_mm"]["mid"], F["lane_gbs"] / F["serdes_mm2_per_lane"]["mid"]),
     BLUE_L, "ser"),
    ("UCIe die-to-die", (ucie_edge, ucie_area), LIGHT, "par"),
    ("HBM3E (GPU)", (hbm_edge, hbm_area), ORANGE, "par"),
]
for lab, (e, a), _, _ in ROWS:
    print(f"{lab:22s} {e:7.1f} GB/s per mm   {a:7.1f} GB/s per mm2")
dens = {lab: v for lab, v, _, _ in ROWS}
assert abs(dens["DDR5 channel"][0] - 10.24) < 0.01 and abs(dens["CXL Gen6 x16"][0] - 26.67) < 0.01

fig, axes = plt.subplots(1, 2, figsize=(8.29, 5.4), sharey=True)
FS = 19.5      # pt; figure shown at 1 inch = 100 px -> ~27 px on the slide
XMAX = (70, 46)
for i, ax in enumerate(axes):
    for y, (lab, vals, col, kind) in enumerate(ROWS):
        v = vals[i]
        shown = min(v, XMAX[i] * 0.86)
        ax.barh(y, shown, height=0.66, color=col, linewidth=0)
        if v > shown:   # off scale: break mark and the true value
            ax.plot([shown * 0.93, shown * 0.97], [y - 0.42, y + 0.42], color=SURFACE, linewidth=6, solid_capstyle="butt")
            ax.text(shown + XMAX[i] * 0.02, y, f"{v:.0f}", va="center", ha="left", fontsize=FS, color=INK, fontweight="bold")
        else:
            ax.text(v + XMAX[i] * 0.02, y, f"{v:.1f}", va="center", ha="left", fontsize=FS,
                    color=INK, fontweight="bold" if lab.startswith(("CXL Gen6", "DDR5")) else "normal")
    ax.set_xlim(0, XMAX[i])
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=8, labelsize=FS, labelcolor=INK)
    ax.tick_params(axis="x", labelsize=FS)
    for yb in (2.5, 5.5):
        ax.axhline(yb, color=MUTED, linewidth=1.2, linestyle=(0, (3, 3)))
axes[0].set_xticks([0, 20, 40, 60])
axes[1].set_xticks([0, 20, 40])
axes[0].set_xlabel("GB/s per mm\nof die edge", fontsize=FS, linespacing=1.0)
axes[1].set_xlabel("GB/s per mm²\nof PHY", fontsize=FS, linespacing=1.0)
axes[0].set_yticks(range(len(ROWS)), [r[0] for r in ROWS])
axes[0].set_ylim(len(ROWS) - 0.5, -0.5)
for t in axes[0].get_yticklabels():
    if t.get_text().startswith("CXL Gen6"):
        t.set_fontweight("bold")
fig.text(0.015, 0.975, "Peak, one direction:", fontsize=FS, color=INK2, ha="left", va="top")
fig.text(0.33, 0.975, "parallel bus", fontsize=FS, color=MUTED, ha="left", va="top", fontweight="bold")
fig.text(0.555, 0.975, "serial (SerDes)", fontsize=FS, color=BLUE, ha="left", va="top", fontweight="bold")
fig.text(0.82, 0.975, "GPU", fontsize=FS, color=ORANGE, ha="left", va="top", fontweight="bold")
fig.subplots_adjust(left=0.29, right=0.975, bottom=0.19, top=0.90, wspace=0.14)
save(fig, "fig_serdes_density", tight=False)

# ---------------------------------------------------------------- drawn diagram: the die edge unrolled, to scale
allowed = ddr["allowed_edge_mm_per_chip"]
fab_ddr = ddr["edge_mm_per_chip"] - ddr["memory_edge_mm_per_chip"]
fab_g6 = g6["edge_mm_per_chip"] - g6["memory_edge_mm_per_chip"]
n_ch = ddr["design"]["units"]
ch_mm = ddr["memory_edge_mm_per_chip"] / n_ch
port = g6["port"]
n_ep, ep_mm = port["endpoints"], port["host_edge_mm"] / port["endpoints"]
ddr_pin_gbps = CI["memory"]["ddr5_rdimm"]["unit_gbs"] * 8 / 64            # 51.2 GB/s over 64 data bits = 6.4 Gb/s
lane_gbps = SA["cxl_gen6"]["lane_gbps"]

fig, ax = plt.subplots(figsize=(7.91, 5.4))
ax.set_xlim(-2, 104)
ax.set_ylim(-80, 6)
ax.axis("off")
FD = 19.5
H = 3.2       # ruler thickness (drawing units)


DIMM_FC, DIMM_EC = "#ecebe5", MUTED     # DRAM modules: neutral in both rows


def fabric_patch(x, y, w):
    return Rectangle((x, y), w, H, facecolor=SURFACE, edgecolor=MUTED, linewidth=1.3, hatch="////")


def ruler(y, mem_len, n, fab, label, col):
    ax.add_patch(Rectangle((0, y - H), allowed, H, facecolor="none", edgecolor=MUTED, linewidth=1.6, linestyle=(0, (4, 3))))
    for j in range(n):
        ax.add_patch(Rectangle((j * mem_len / n, y - H), mem_len / n, H, facecolor=col, edgecolor=SURFACE, linewidth=1.5))
    ax.add_patch(fabric_patch(mem_len, y - H, fab))
    ax.text(0, y + 1.2, label, fontsize=FD, color=INK, ha="left", va="bottom", fontweight="bold")


# Row A: direct DDR5, 12 channels, many slow wires, DIMMs right next to the chip
yA = 0
ruler(yA, ddr["memory_edge_mm_per_chip"], n_ch, fab_ddr,
      f"Parallel: direct DDR5, {ddr['memory_edge_mm_per_chip']:.0f} mm of edge", INK2)
for j in range(n_ch):
    x0 = j * ch_mm
    for w in range(7):      # schematic fan: many wires per channel
        xs = x0 + 0.6 + w * (ch_mm - 1.2) / 6
        ax.plot([xs, xs], [yA - H, yA - H - 4.5], color=INK2, linewidth=1.1)
    ax.add_patch(Rectangle((x0 + 0.5, yA - H - 13.5), ch_mm - 1.0, 9, facecolor=DIMM_FC, edgecolor=DIMM_EC, linewidth=1.3))
ax.text(ddr["memory_edge_mm_per_chip"] + 3, yA - H - 2.0,
        f"64 data + 16 ECC\nwires, {ddr_pin_gbps:.1f} Gb/s each;\nDIMMs beside the chip",
        fontsize=FD, color=INK2, ha="left", va="top", linespacing=1.05)
ax.text(0, yA - H - 15.5, f"{n_ch} channels × {ch_mm:.1f} mm; die {ddr['die_mm2']:.0f} mm²",
        fontsize=FD, color=INK2, ha="left", va="top")
ax.text(allowed, yA + 1.2, f"usable {allowed:.0f} mm", fontsize=FD, color=MUTED, ha="right", va="bottom")

# Row B: Gen6 CXL, 3 x16 ports, few fast lanes, a controller chip in front of 4 DIMMs each, further away.
# Port j drops to row (n-1-j) so no wire crosses another.
yB = -31
ruler(yB, port["host_edge_mm"], n_ep, fab_g6, f"Serial: Gen6 CXL, {port['host_edge_mm']:.1f} mm of edge", BLUE)
CX, ROW = 30, 9.0
for j in range(n_ep):
    x0 = j * ep_mm + ep_mm / 2
    yr = yB - H - 6 - ROW * (n_ep - 1 - j)
    for dx in (-0.8, 0.8):   # two lines drawn per port (stand for 16 lanes each way)
        ax.plot([x0 + dx, x0 + dx, CX], [yB - H, yr + dx * 0.9, yr + dx * 0.9], color=BLUE, linewidth=2.4,
                solid_joinstyle="miter")
    ax.add_patch(FancyBboxPatch((CX, yr - 2.6), 8.0, 5.2, boxstyle="round,pad=0.2", facecolor=INK, edgecolor=INK))
    for d in range(port["dimms_per_endpoint"]):
        ax.add_patch(Rectangle((CX + 9.4 + d * 3.0, yr - 3.4), 2.3, 6.8, facecolor=DIMM_FC, edgecolor=DIMM_EC, linewidth=1.1))
ax.text(CX + 9.4 + 4 * 3.0 + 2.5, yB - H - 3.0,
        f"16 lanes each way,\n{lane_gbps} Gb/s per lane;\nlonger board reach;\na CXL controller chip\nper {port['dimms_per_endpoint']} DIMMs",
        fontsize=FD, color=INK2, ha="left", va="top", linespacing=1.05)
ax.text(0, yB - H - 6 - ROW * (n_ep - 1) - 5.2, f"{n_ep} ports × {ep_mm:.1f} mm; die {g6['die_mm2']:.0f} mm²",
        fontsize=FD, color=INK2, ha="left", va="top")
# legend for the ruler colours
yl = -71.5
ax.add_patch(Rectangle((0, yl - 1.3), 3, 2.6, facecolor=INK2))
ax.text(4, yl, "DDR5 channel", fontsize=FD, color=INK2, va="center")
ax.add_patch(Rectangle((33, yl - 1.3), 3, 2.6, facecolor=BLUE))
ax.text(37, yl, "CXL port", fontsize=FD, color=INK2, va="center")
ax.add_patch(fabric_patch(58, yl - 1.3, 4))
ax.text(63, yl, "fabric SerDes", fontsize=FD, color=INK2, va="center")
yl2 = -77.0
ax.add_patch(Rectangle((0, yl2 - 1.3), 4, 2.6, facecolor="none", edgecolor=MUTED, linewidth=1.6, linestyle=(0, (4, 3))))
ax.text(5.5, yl2, f"usable edge: {CI['silicon']['usable_perimeter']:.0%} of the perimeter of an "
        f"{CI['silicon']['max_die_mm2']} mm² die".replace("%", " %"), fontsize=FD, color=INK2, va="center")
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.01, top=0.99)
save(fig, "fig_serdes_layout", tight=False)

# ---------------------------------------------------------------- waterfall: where Gen6's tokens per four-year $ go
W = "deepseek_v3_35"          # DeepSeek-R1 8k at 35 output tokens/s per user (search set; slide 28 notes)
t0, t1 = ddr["workloads"][W]["tok_s"], g6["workloads"][W]["tok_s"]
c0, c1 = ddr["four_year_usd"], g6["four_year_usd"]
margin = ddr["price_usd"] / sum(ddr["parts"].values())                    # OEM margin multiplier (1.13)
assert abs(margin - g6["price_usd"] / sum(g6["parts"].values())) < 1e-9
per_kw = (c0 - ddr["price_usd"]) / (ddr["power_w"] / 1000)                # four-year energy + facility, $/kW
assert abs(per_kw - (c1 - g6["price_usd"]) / (g6["power_w"] / 1000)) < 1e-6
dp = {k: g6["parts"].get(k, 0) - ddr["parts"].get(k, 0) for k in set(g6["parts"]) | set(ddr["parts"])}
steps = [  # (label, change in four-year $, or None for the token step)
    ("Slower\nlink", None),
    ("24 CXL\ncontrollers", dp["memory_controllers"] * margin),
    ("Power and\nboards", (g6["power_w"] - ddr["power_w"]) / 1000 * per_kw + (dp["boards"] + dp["power_cooling"]) * margin),
    ("Smaller\ndies", dp["chips"] * margin),
]
assert abs(sum(s[1] for s in steps if s[1] is not None) - (c1 - c0)) < 1e-3
bw_share = g6["attained_tbs_box"] / ddr["attained_tbs_box"]
assert abs(bw_share - 0.857) < 0.001
v = t0 / c0 * 1e6
levels = [("Direct\nDDR5", v)]
cost, tok = c0, t0
for lab, dc in steps:
    if dc is None:
        tok = t1
    else:
        cost += dc
    levels.append((lab, tok / cost * 1e6))
end = t1 / c1 * 1e6
assert abs(levels[-1][1] - end) < 1e-6 and abs(end / levels[0][1] - g6["value_vs_ddr5"][W]) < 1e-9
for lab, val in levels:
    print(f"{lab!r:40s} {val:8.1f} tokens/s per $1M four-year")

# r37 visual B M4: 11.5 in for ~1100 px on the slide (was 9.45 in at 888 px), text 20-22 pt (>= 26 px on the slide)
fig, ax = plt.subplots(figsize=(11.5, 5.0))
FW = 22
xs = list(range(len(levels) + 1))
prev = levels[0][1]
ax.bar(0, prev, width=0.64, color=INK2)
ax.text(0, prev + 25, f"{prev:,.0f}", ha="center", va="bottom", fontsize=FW, color=INK, fontweight="bold")
for i, (lab, val) in enumerate(levels[1:], start=1):
    lo, hi = min(prev, val), max(prev, val)
    col = RED if val < prev else "#2E7D32"   # gain: green (deck p-ok)
    ax.bar(i, hi - lo, bottom=lo, width=0.64, color=col)
    ax.plot([i - 1 + 0.32, i - 0.32], [prev, prev], color=MUTED, linewidth=1.3)
    d = val - prev
    ax.text(i, hi + 25, f"{d:+,.0f}".replace("-", "−"), ha="center", va="bottom", fontsize=FW, color=INK)
    prev = val
ax.plot([len(levels) - 1 + 0.32, len(levels) - 0.32], [prev, prev], color=MUTED, linewidth=1.3)
ax.bar(len(levels), end, width=0.64, color=BLUE)
ax.text(len(levels), end + 25, f"{end:,.0f}", ha="center", va="bottom", fontsize=FW, color=INK, fontweight="bold")
labels = [levels[0][0]] + [lab for lab, _ in steps] + ["Gen6\nCXL"]
ax.set_xticks(xs, labels, fontsize=FW - 2, linespacing=1.0)
ax.tick_params(axis="x", length=0, pad=6)
ax.set_xlim(-0.55, len(levels) + 0.55)
ax.set_ylim(0, 1700)
ax.set_yticks([0, 500, 1000, 1500])
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{x:,.0f}"))
ax.tick_params(axis="y", labelsize=FW - 1)
ax.set_ylabel("Tokens/s per $1M\nof four-year cost", fontsize=FW - 1, linespacing=1.0)
ax.grid(axis="y", color=GRID)
fig.subplots_adjust(left=0.165, right=0.995, bottom=0.2, top=0.955)
save(fig, "fig_serdes_waterfall", tight=False)

# ---------------------------------------------------------------- per compute chip: what changed (absolute units)
fp8_w = CI["silicon"]["fp8_w_per_tflops"]["mid"]
ddr_mem_w = ddr["nominal_dram_gbs_per_chip"] * 8 * CI["memory"]["ddr5_rdimm"]["io_pj_per_bit"]["mid"] / 1000
g6_mem_w = port["host_phy_w"] + port["host_protocol_w"] + port["endpoint_w"] + port["dram_w"]
# check the split against the file: chassis power difference is all memory path
assert abs((g6_mem_w - ddr_mem_w) * 8 - (g6["power_w"] - ddr["power_w"])) < 0.5
panels = [
    ("Die edge per chip (mm)", ddr["edge_mm_per_chip"], g6["edge_mm_per_chip"], allowed, f"usable {allowed:.0f}", "{:.0f}"),
    ("Die area per chip (mm²)", ddr["die_mm2"], g6["die_mm2"], None, None, "{:.0f}"),
    ("Read bandwidth per chip (GB/s)", ddr["attained_gbs_per_chip"], g6["attained_gbs_per_chip"], None, None, "{:.0f}"),
    ("Memory-path power per chip (W)", ddr_mem_w, g6_mem_w, None, None, "{:.0f}"),
]
fig, axs = plt.subplots(4, 1, figsize=(5.36, 5.0))
FP = 19.5
for ax, (title, a, b, ref, reflab, fmt) in zip(axs, panels):
    top = max(a, b, ref or 0) * 1.32
    ax.barh([0, 1], [a, b], height=0.72, color=[INK2, BLUE])
    for y, val in ((0, a), (1, b)):
        lab = fmt.format(val)
        if title.startswith("Die edge"):   # hatched part = fabric SerDes, as on the layout figure
            m = (ddr, g6)[y]["memory_edge_mm_per_chip"]
            ax.barh(y, val - m, left=m, height=0.72, facecolor=SURFACE, edgecolor=MUTED, linewidth=1.3, hatch="////")
        ax.text(val + top * 0.015, y, lab, va="center", ha="left", fontsize=FP, color=INK)
    if ref:
        ax.axvline(ref, color=RED, linewidth=2.2, linestyle=(0, (3, 2)))
        ax.text(ref - top * 0.015, 1.0, reflab, color=RED, fontsize=FP, ha="right", va="center")
    ax.set_xlim(0, top)
    ax.set_ylim(1.6, -0.6)
    ax.set_yticks([0, 1], ["DDR5", "Gen6"])
    ax.tick_params(axis="y", length=0, labelsize=FP, labelcolor=INK)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.set_title(title, fontsize=FP, loc="left", color=INK, pad=3)
fig.subplots_adjust(left=0.17, right=0.98, bottom=0.01, top=0.92, hspace=0.75)
save(fig, "fig_serdes_perchip", tight=False)
print("ddr mem W", ddr_mem_w, "g6 mem W", g6_mem_w, "bw share", bw_share)
