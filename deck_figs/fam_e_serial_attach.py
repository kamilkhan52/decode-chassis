"""fig_serial_attach.png and fig_serial_window.png (EXP23): serial memory attach at equal installed capacity.

fig_serial_attach: per memory interface, (a) memory-interface edge per compute chip (mm), (b) chassis bandwidth
(TB/s), (c) tokens per four-year $ relative to the direct-DDR5 fixed chassis (NOT ÷ B300), range over the three
shared workloads (DeepSeek-R1 8k, Qwen3-235B 8k, DeepSeek-V3.2 128k) at 35 tok/s per user. Every row installs
1,536 GB, 960 FP8 TFLOP/s and 128 fabric lanes (asserted). Direct GDDR7 is off scale and annotated, not plotted.
fig_serial_window: chassis bandwidth vs read window in flight per endpoint (4, 16, 64 KiB modeled points) for
Gen6 CXL, Gen5 CXL and buffered DDR4, with the window each needs (bytes_in_flight) marked; direct DDR5 as a reference line.
Data: results/EXP23/comparison.json -> pairs[k].{memory_edge_mm_per_chip, attained_tbs_box, value_vs_ddr5,
capacity_gb, fp8_tflops, fabric_lanes}; sensitivity[k].window_*_kib.attained_tbs_box; pairs[k].port.bytes_in_flight.
"""
from fam_e_common import close, load
from style import BLUE, BLUE_L, GRID, INK, INK2, MUTED, LIGHT, SURFACE, apply, plt, save
from matplotlib.ticker import FuncFormatter

apply()
d = load("EXP23/comparison.json")
P = d["pairs"]
ROWS = [("direct_ddr5", "Direct DDR5", INK2), ("direct_lpddr5x", "Direct LPDDR5X", BLUE_L),
        ("cxl_gen6", "Gen6 CXL", BLUE), ("omi_power10", "Buffered DDR4", BLUE_L), ("cxl_gen5", "Gen5 CXL", BLUE_L)]
for k in P:
    assert (P[k]["capacity_gb"], P[k]["fp8_tflops"], P[k]["fabric_lanes"]) == (1536, 960, 128), k
EXP = {"direct_ddr5": (3.05, 60.0, 1.0, 1.0), "cxl_gen6": (2.61, 14.4, 0.766, 0.778),
       "cxl_gen5": (1.14, 11.52, 0.249, 0.263), "omi_power10": (1.52, 23.04, 0.369, 0.381),
       "direct_lpddr5x": (2.29, 28.8, 0.834, 0.845), "direct_gddr7": (17.78, 72.0, 4.109, 7.750)}
vals = {}
for k, (bw, edge, lo, hi) in EXP.items():
    r = P[k]
    v = list(r["value_vs_ddr5"].values())
    close(r["attained_tbs_box"], bw, 0.006, f"{k} TB/s")
    close(r["memory_edge_mm_per_chip"], edge, 0.01, f"{k} edge mm")
    close(min(v), lo, 0.0015, f"{k} value low"); close(max(v), hi, 0.0015, f"{k} value high")
    vals[k] = (r["memory_edge_mm_per_chip"], r["attained_tbs_box"], min(v), max(v))

# ------------------------------------------------------------------ figure 1: three aligned bar panels
fig, axes = plt.subplots(1, 3, figsize=(17, 6.0), sharey=True)
names = [n for _, n, _ in ROWS]
ys = range(len(ROWS))
specs = [(0, "Memory interface edge\nper chip (mm)", [0, 20, 40, 60], 78, lambda v: f"{v:.1f}"),
         (1, "Chassis bandwidth\n(TB/s)", [0, 1, 2, 3], 3.95, lambda v: f"{v:.2f}"),
         (2, "Tokens per four-year $\n÷ direct DDR5 chassis", [0, 0.5, 1.0], 1.42, None)]
for ax, (idx, xlabel, ticks, xmax, fmt) in zip(axes, specs):
    for y, (k, name, color) in zip(ys, ROWS):
        e, bw, lo, hi = vals[k]
        v = [e, bw, lo][idx]
        ax.barh(y, v, height=0.62, color=color, edgecolor="white", linewidth=0)
        if idx == 2:
            lab = "1×" if k == "direct_ddr5" else f"{lo:.2f}–{hi:.2f}×"
        else:
            lab = fmt(v)
        ax.text(v + xmax * 0.025, y, lab, va="center", ha="left", fontsize=25,
                color=INK, fontweight="bold" if k == "cxl_gen6" else "normal")
    ax.set_xticks(ticks)
    ax.set_xlim(0, xmax)
    ax.set_xlabel(xlabel, fontsize=25, linespacing=1.1)
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=10, labelsize=27, labelcolor=INK)
    ax.tick_params(axis="x", labelsize=24)
axes[2].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))
axes[0].set_yticks(list(ys), names)
axes[0].set_ylim(len(ROWS) - 0.5, -0.5)
for lab in axes[0].get_yticklabels():
    if lab.get_text() == "Gen6 CXL":
        lab.set_fontweight("bold")
g = vals["direct_gddr7"]
fig.text(0.985, 0.975, f"Direct GDDR7, off scale: {g[0]:.0f} mm, {g[1]:.1f} TB/s, {g[2]:.2f}–{g[3]:.2f}×",
         ha="right", va="top", fontsize=24, color=INK2)
fig.subplots_adjust(left=0.19, right=0.985, bottom=0.22, top=0.88, wspace=0.12)
save(fig, "fig_serial_attach", tight=False)

# ------------------------------------------------------------------ figure 2: read window in flight
S = d["sensitivity"]
fig, ax = plt.subplots(figsize=(17, 6.0))
SERIES = [("cxl_gen6", "Gen6 CXL", BLUE, "o", "-"), ("cxl_gen5", "Gen5 CXL", "#7fb0e8", "s", "--"),
          ("omi_power10", "Buffered DDR4", MUTED, "^", "-.")]
close(S["cxl_gen6"]["window_4_kib"]["attained_tbs_box"], 0.41, 0.006, "Gen6 at 4 KiB")
close(S["cxl_gen5"]["window_4_kib"]["attained_tbs_box"], 0.41, 0.006, "Gen5 at 4 KiB")
close(S["cxl_gen6"]["window_64_kib"]["attained_tbs_box"], 2.61, 0.006, "Gen6 at 64 KiB")
close(P["cxl_gen6"]["port"]["bytes_in_flight"] / 1024, 25.4, 0.05, "Gen6 window needed KiB")
ddr5 = vals["direct_ddr5"][1]
ax.axhline(ddr5, color=INK2, linewidth=2.6, linestyle=(0, (2, 2)))
ax.text(70, ddr5 + 0.06, f"direct DDR5 {ddr5:.2f} TB/s", ha="right", va="bottom", fontsize=25, color=INK2)
end_y = {}
for k, name, color, mk, ls in SERIES:
    rows = [r for n, r in S[k].items() if n.startswith("window_")]
    kib = [r["port"]["window_bytes"] / 1024 for r in rows]
    bw = [r["attained_tbs_box"] for r in rows]
    port = P[k]["port"]
    knee = port["unconstrained_gbs"] * port["rtt_ns"] / 1024  # bytes in flight to cover the round trip (KiB)
    close(knee, port["bytes_in_flight"] / 1024, 0.05, f"{k} knee")
    xs = [min(kib) * (max(kib) / min(kib)) ** (i / 200) for i in range(201)]
    ax.plot(xs, [bw[-1] * min(x / knee, 1) for x in xs], color=color, linestyle=ls, linewidth=4.5, zorder=2)
    ax.plot(kib, bw, mk, color=color, markersize=18, markeredgecolor="white", markeredgewidth=2, zorder=3)
    if 4 < knee < 64:
        ax.plot(knee, bw[-1], "o", markersize=14, markerfacecolor=SURFACE, markeredgecolor=color,
                markeredgewidth=3, zorder=4)
    end_y[k] = bw[-1]
    ax.text(70, bw[-1], name, ha="left", va="center", fontsize=26, color=INK if color != MUTED else INK2)
kg6 = P["cxl_gen6"]["port"]["bytes_in_flight"] / 1024
ax.annotate(f"Gen6 needs {kg6:.1f} KiB in flight\n({P['cxl_gen6']['port']['reads_64b_in_flight']} reads of 64 B)",
            (kg6, end_y["cxl_gen6"]), xytext=(4.3, 3.0), fontsize=25, color=INK, ha="left", va="top",
            arrowprops=dict(arrowstyle="-", color=INK2, linewidth=1.8))
g4 = S["cxl_gen6"]["window_4_kib"]["attained_tbs_box"]
ax.annotate(f"4 KiB: both CXL {g4:.2f} TB/s", (4, g4), xytext=(6.5, 0.2), fontsize=25, color=INK, va="center",
            arrowprops=dict(arrowstyle="-", color=INK2, linewidth=1.8))
ax.set_xscale("log", base=2)
ax.set_xticks([4, 8, 16, 32, 64], ["4", "8", "16", "32", "64"])
ax.set_xlim(3.4, 120)
ax.set_ylim(0, 3.4)
ax.set_yticks([0, 1, 2, 3])
ax.grid(axis="y", color=GRID)
ax.set_xlabel("Read window in flight per memory endpoint (KiB, log scale)", fontsize=26)
ax.set_ylabel("Chassis bandwidth (TB/s)", fontsize=26)
fig.subplots_adjust(left=0.08, right=0.985, bottom=0.16, top=0.97)
save(fig, "fig_serial_window", tight=False)
