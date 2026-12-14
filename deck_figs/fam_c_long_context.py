"""fig_long_context (slide 18, long_context): DeepSeek-V3.2 with sparse attention, chassis ÷ HGX B300 vs input context.

Drawn in real units since 14 Dec 2026 (Kamil's "No ratio axes" rule): grouped bars per context, HGX B300 (orange) and the
chassis at GPU-equal overheads (blue), the reference setting as a dashed level on the chassis bar; y = thousand tokens/s
per $1M of purchase price (left) or of four-year cost (right); chassis ÷ B300 ratios only as labels.

Left panel: tokens/s per purchase $ (EXP08's metric), GPU-equal overheads and reference setting, 35 tok/s per user, plus
the post-hoc launch-day attention reading at 128k (EXP08 summary_eta.json). Right panel: tokens/s per four-year $ of the
same designs, computed here with the project's own four-year formula (tools/exp04_analyze.py: price + kW x PER_KW_4YR,
GPU 14 kW; constants from tools/exp03_analyze.py) from EXP08's per-case files; at 128k this reproduces EXP09's DRAM-only
column exactly (asserted). At 64k EXP09's DRAM-only design differs from EXP08's winner (EXP09's grid fixes 8 SerDes
lanes; EXP08's 64k winner has 16), so EXP09's 0.79 / 0.66 is not the four-year value of EXP08's design: see FIGURES_C.md.

Data (read-only): results/EXP08/summary.json (rows model, isl, u, setting, per_usd, throughput);
results/EXP08/isl_*/cases/deepseek_v32_fp4_35_<setting>.json (best.tok_s, price_usd, power_kw; gpu_price_usd);
results/EXP08/summary_eta.json; results/EXP09/analysis.json (rows dram_only_4yr, dram_only_purchase).
Usage: cd deck_figs && python3 -B fam_c_long_context.py
"""
import json
import sys

from style import (apply, save, BLUE, BLUE_L, ORANGE, RED, INK, INK2, MUTED, GRID, SURFACE, RES, REPO)
import matplotlib.pyplot as plt

sys.path.insert(0, str(REPO / "tools"))
from exp03_analyze import GPU_KW, PER_KW_4YR  # noqa: E402  (four-year constants: $/kW over 4 years, B300 14 kW)

ISL = [32768, 65536, 131072]
XL = ["32k", "64k", "128k"]
SET = {"gpu_equal_overheads": "GPU-equal overheads", "reference": "reference setting"}
U = 35

summ = json.loads((RES / "EXP08" / "summary.json").read_text())
eta = json.loads((RES / "EXP08" / "summary_eta.json").read_text())
e9 = json.loads((RES / "EXP09" / "analysis.json").read_text())


def row(isl, st):
    r = [x for x in summ if x["model"] == "deepseek_v32" and x["isl"] == isl and x["u"] == U and x["setting"] == st]
    assert len(r) == 1, (isl, st)
    return r[0]


purchase, thr, four = {}, {}, {}
absP, absF, g_absP, g_absF = {}, {}, {}, {}
for st in SET:
    purchase[st], thr[st], four[st] = [], [], []
    for isl in ISL:
        r = row(isl, st)
        c = json.loads((RES / "EXP08" / f"isl_{isl}" / "cases" / f"deepseek_v32_fp4_{U}_{st}.json").read_text())
        b, gpu, gp = c["best"], r["gpu_tok_s"], c["gpu_price_usd"]
        # purchase ratio recomputed from the case file must equal the summary
        assert abs(b["tok_s"] / b["price_usd"] / (gpu / gp) - r["per_usd"]) < 0.002, (isl, st)
        purchase[st].append(r["per_usd"])
        thr[st].append(r["throughput"])
        four[st].append((b["tok_s"] / (b["price_usd"] + b["power_kw"] * PER_KW_4YR)) / (gpu / (gp + GPU_KW * PER_KW_4YR)))
        # absolute values (tokens/s per $1M = thousand tokens/s per $1,000 x 1e3); "No ratio axes" rule, 14 Dec 2026
        absP.setdefault(st, []).append(b["tok_s"] / b["price_usd"] * 1e6)
        absF.setdefault(st, []).append(b["tok_s"] / (b["price_usd"] + b["power_kw"] * PER_KW_4YR) * 1e6)
        g_absP[isl] = gpu / gp * 1e6
        g_absF[isl] = gpu / (gp + GPU_KW * PER_KW_4YR) * 1e6

# Values INVENTORY quotes (EXP08 row; section 1): 0.94/1.08/1.30 GPU-equal, 0.82/0.93/1.10 reference; throughput 0.49/0.50/0.47
assert [round(v, 2) for v in purchase["gpu_equal_overheads"]] == [0.94, 1.08, 1.30], purchase
assert [round(v, 2) for v in purchase["reference"]] == [0.82, 0.93, 1.10], purchase
assert all(abs(a - b) <= 0.0051 for a, b in zip(thr["gpu_equal_overheads"], [0.49, 0.50, 0.47])), thr
# four-year at 128k must reproduce EXP09's DRAM-only column (INVENTORY: 1.03 / 0.87)
e9_128 = {r["setting"]: r for r in e9["rows"] if r["isl"] == 131072}
for st in SET:
    assert abs(four[st][2] - e9_128[st]["dram_only_4yr"]) < 0.001, (st, four[st][2])
assert round(four["gpu_equal_overheads"][2], 2) == 1.03 and round(four["reference"][2], 2) == 0.87
# 64k: report (do not fail) the disagreement with EXP09 / INVENTORY's 0.79 / 0.66
e9_64 = {r["setting"]: r for r in e9["rows"] if r["isl"] == 65536}
for st in SET:
    print(f"64k {st}: four-year of EXP08 design {four[st][1]:.3f} vs EXP09 DRAM-only {e9_64[st]['dram_only_4yr']:.3f} "
          f"(EXP09 design: {e9_64[st]['dram_only_design']})")
# launch-day attention at 128k (post hoc): INVENTORY 0.60 / 0.94
launch = sorted(r["per_usd"] for r in eta if r["model"] == "deepseek_v32" and r["isl"] == 131072
                and r["setting"] == "gpu_equal_overheads")
assert [round(v, 2) for v in launch] == [0.60, 0.94], launch

# the B300 is one number per context in both settings (same server, same model run)
for isl in ISL:
    assert len({row(isl, st)["gpu_tok_s"] for st in SET}) == 1, isl
assert all(r["gpu_tok_s"] == row(131072, "gpu_equal_overheads")["gpu_tok_s"] for r in eta
           if r["isl"] == 131072 and r["model"] == "deepseek_v32")
for st in SET:                                                   # absolute / B300 reproduces the ratios plotted before
    for i, isl in enumerate(ISL):
        assert abs(absP[st][i] / g_absP[isl] - purchase[st][i]) < 0.002 and abs(absF[st][i] / g_absF[isl] - four[st][i]) < 1e-9

apply()
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator
fig, axes = plt.subplots(1, 2, figsize=(17, 6.9))
x = [0, 1, 2]
W = 0.36
panels = [(axes[0], absP, g_absP, purchase, "Per purchase price", "Thousand tokens/s\nper \\$1M purchase price"),
          (axes[1], absF, g_absF, four, "Per four-year cost (price + power)", "Thousand tokens/s\nper \\$1M four-year cost")]
for ax, A, GA, Rt, title, ylab in panels:
    ax.grid(axis="y", color=GRID, lw=1)
    gv = [GA[i] / 1e3 for i in ISL]
    ge = [v / 1e3 for v in A["gpu_equal_overheads"]]
    rf = [v / 1e3 for v in A["reference"]]
    ax.bar([xi - W / 2 for xi in x], gv, W * 0.94, color=ORANGE, zorder=3)
    ax.bar([xi + W / 2 for xi in x], ge, W * 0.94, color=BLUE, zorder=3)
    for xi, r in zip(x, rf):         # reference setting: black dashed level across the chassis bar
        ax.plot([xi + W / 2 - W * 0.47, xi + W / 2 + W * 0.47], [r, r], color=INK, lw=3.5, ls=(0, (2.2, 1.2)), zorder=5)
    top = max(gv + ge)
    for xi, g, a, r1, r2 in zip(x, gv, ge, Rt["gpu_equal_overheads"], Rt["reference"]):
        yl = max(a, g) + top * 0.02
        if ax is axes[0] and yl - top * 0.03 < 1.5 * g < yl + top * 0.34:   # keep the labels clear of the support bar
            yl = 1.5 * g + top * 0.04
        ax.text(xi + W / 2, yl, f"ref {r2:.2f}×", ha="center", va="bottom", fontsize=24, color=INK2, zorder=6)
        ax.text(xi + W / 2, yl + top * 0.115, f"{r1:.2f}×", ha="center", va="bottom", fontsize=25, color=INK,
                weight="bold", zorder=6)
    ax.set_xticks(x, XL)
    ax.set_xlim(-0.5, 2.5)
    ax.set_title(title, fontsize=27, color=INK, pad=10)
    ax.set_xlabel("Input context, tokens")
    ax.set_ylabel(ylab, linespacing=1.05)
    ax.yaxis.set_major_locator(MultipleLocator(50))
    ax.set_ylim(0, top * 1.38)

ax = axes[0]
gv0 = [g_absP[i] / 1e3 for i in ISL]
for xi, g in zip(x, gv0):     # preregistered support bar: 1.5 x the B300, per purchase $ (with >= 0.5x throughput)
    ax.plot([xi - W, xi + W], [1.5 * g, 1.5 * g], color=RED, lw=2.6, ls=(0, (5, 3)), zorder=5)
ax.text(0.15 + W, 1.5 * gv0[0], "1.5 × B300", fontsize=24, color=RED, va="center", ha="left")
ax.set_ylim(0, 1.5 * gv0[0] * 1.08)
# launch-day attention at 128k (same B300): red range drawn on the GPU-equal bar
lv = [v * g_absP[131072] / 1e3 for v in launch]
ax.plot([2 + W / 2] * 2, lv, color=RED, lw=4.5, solid_capstyle="round", zorder=6)
ax.scatter([2 + W / 2] * 2, lv, s=170, facecolors=SURFACE, edgecolors=RED, linewidths=3, zorder=7)
fig.text(0.012, 0.02, f"red ○–○ on the 128k bar: launch-day attention, {launch[0]:.2f}–{launch[1]:.2f}×", fontsize=24,
         color=RED, ha="left", va="bottom")
fig.text(0.988, 0.02, "labels: chassis ÷ B300", fontsize=24, color=INK2, ha="right", va="bottom")
handles = [plt.Rectangle((0, 0), 1, 1, fc=ORANGE, label="HGX B300"),
           plt.Rectangle((0, 0), 1, 1, fc=BLUE, label="Chassis, GPU-equal overheads"),
           Line2D([], [], color=INK, lw=3.5, ls=(0, (2.2, 1.2)), label="Chassis, reference setting (ref)")]
fig.legend(handles=handles, loc="upper center", ncol=3, fontsize=24, frameon=False, handlelength=1.6,
           columnspacing=1.4, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(w_pad=2.5, rect=(0, 0.06, 1, 0.92))
save(fig, "fig_long_context", tight=False)
for st in SET:
    print(st, "abs purchase", [round(v / 1e3, 1) for v in absP[st]], "abs four-year", [round(v / 1e3, 1) for v in absF[st]])
print("B300 purchase", [round(g_absP[i] / 1e3, 1) for i in ISL], "four-year", [round(g_absF[i] / 1e3, 1) for i in ISL])
for st in SET:
    print(st, "purchase", [round(v, 3) for v in purchase[st]], "four-year", [round(v, 3) for v in four[st]],
          "throughput", thr[st])
