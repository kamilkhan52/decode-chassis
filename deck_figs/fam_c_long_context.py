"""fig_long_context (slide 18, long_context): DeepSeek-V3.2 with sparse attention, chassis ÷ HGX B300 vs input context.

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

from style import (apply, save, BLUE, BLUE_L, RED, INK, INK2, MUTED, GRID, SURFACE, RES, REPO)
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

apply()
fig, axes = plt.subplots(1, 2, figsize=(17, 6.0), sharey=True)
x = [0, 1, 2]
STY = {"gpu_equal_overheads": dict(color=BLUE, ls="-", mfc=BLUE),
       "reference": dict(color="#7fa9e0", ls=(0, (5, 3)), mfc=SURFACE)}
panels = [(axes[0], purchase, "Tokens/s per purchase $"), (axes[1], four, "Tokens/s per four-year $")]
for ax, data, title in panels:
    ax.axhline(1.0, color=INK2, lw=1.8, zorder=1)
    ax.grid(axis="y", color=GRID, lw=1)
    for st in SET:
        s = STY[st]
        ax.plot(x, data[st], color=s["color"], ls=s["ls"], lw=3.5, zorder=3)
        ax.scatter(x, data[st], s=260, color=s["color"], facecolors=s["mfc"], edgecolors=s["color"] if
                   s["mfc"] == SURFACE else SURFACE, linewidths=3 if s["mfc"] == SURFACE else 2, zorder=4)
        for xi, v in zip(x, data[st]):
            if st == "gpu_equal_overheads" and ax is axes[1] and xi == 1:   # 0.91: below-left, between the two lines, clear of parity
                ax.annotate(f"{v:.2f}", (xi, v), xytext=(-14, -12), textcoords="offset points", ha="right",
                            va="top", fontsize=25, color=INK, bbox=dict(fc="#FBFBF8", ec="none", pad=1), zorder=5)
            elif st == "gpu_equal_overheads":
                ax.annotate(f"{v:.2f}", (xi, v), xytext=(0, 13), textcoords="offset points", ha="center",
                            va="bottom", fontsize=25, color=INK)
            elif xi < 2:   # below-right of the point, clear of the rising lines
                ax.annotate(f"{v:.2f}", (xi, v), xytext=(16, -6), textcoords="offset points", ha="left",
                            va="top", fontsize=25, color=INK2)
            elif ax is axes[0]:   # 128k, purchase: right of the point, clear of the parity line
                ax.annotate(f"{v:.2f}", (xi, v), xytext=(18, 0), textcoords="offset points", ha="left",
                            va="center", fontsize=25, color=INK2)
            else:   # 128k, four-year: below the point (line label sits to its right)
                ax.annotate(f"{v:.2f}", (xi, v), xytext=(0, -16), textcoords="offset points", ha="center",
                            va="top", fontsize=25, color=INK2)
    ax.set_xticks(x, XL)
    ax.set_xlim(-0.35, 2.75)
    ax.set_title(title, fontsize=28, color=INK, pad=12)
    ax.set_xlabel("Input context, tokens")

ax = axes[0]
# support bar (preregistered, per purchase $, needs >= 0.5x throughput)
ax.axhline(1.5, color=RED, lw=2.2, ls=(0, (6, 4)), zorder=1)
ax.text(-0.3, 1.52, "support bar 1.5× (with ≥ 0.5× throughput)", fontsize=24, color=RED, va="bottom")
# launch-day attention at 128k
xl = 2.38
ax.plot([xl, xl], launch, color=RED, lw=4, solid_capstyle="round", zorder=3)
ax.scatter([xl, xl], launch, s=200, facecolors=SURFACE, edgecolors=RED, linewidths=3, zorder=4)
ax.text(xl + 0.07, sum(launch) / 2, "launch-day\nattention\n" + f"{launch[0]:.2f}–{launch[1]:.2f}", fontsize=24,
        color=RED, va="center", ha="left", linespacing=1.05)
ax.set_xlim(-0.35, 3.0)
ax.set_ylabel("Chassis ÷ HGX B300")
# direct line labels at the right end of the four-year panel; parity label at its left
a1 = axes[1]
a1.text(2.3, four["gpu_equal_overheads"][2] + 0.06, "GPU-equal\noverheads", color=BLUE, fontsize=25, ha="left", va="center",
        linespacing=1.0)
a1.text(2.3, four["reference"][2] - 0.08, "reference\nsetting", color="#5b8fd4", fontsize=25, ha="left", va="center",
        linespacing=1.0)
a1.set_xlim(-0.35, 3.3)
a1.tick_params(axis="y", labelleft=True)   # same scale as the left panel, labelled for phone readers
a1.text(-0.3, 1.0 + 0.015, "parity", fontsize=24, color=INK2, va="bottom", ha="left")
ax.set_ylim(0.5, 1.65)
ax.set_yticks([0.6, 0.8, 1.0, 1.2, 1.4, 1.6], ["0.6×", "0.8×", "1.0×", "1.2×", "1.4×", "1.6×"])
fig.tight_layout(w_pad=2.5)
save(fig, "fig_long_context", tight=False)
for st in SET:
    print(st, "purchase", [round(v, 3) for v in purchase[st]], "four-year", [round(v, 3) for v in four[st]],
          "throughput", thr[st])
