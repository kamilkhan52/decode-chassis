"""fig_speed (slide `speed`): DeepSeek-R1 tokens/s per $1M of purchase price for the HGX B300 and the chassis at each
per-user speed, GPU-equal overheads; chassis as fitted and with the GPU's measured ÷ model factor shared. Bars, not a
ratio axis (Kamil 6 Dec, DECK_RULES "No ratio axes"); the chassis ÷ B300 ratio is the bar label.

Data: results/EXP06/run/cases/deepseek_v3_fp4_<u>_gpu_equal_overheads.json (best.tok_s_per_kusd, gpu_tok_s_per_kusd,
model_correction), cross-checked against results/EXP06/run/analysis.csv per_usd and symmetric_per_usd [model].
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_speed.py
"""
import matplotlib.pyplot as plt
import numpy as np

from fam_b_common import close, exp06, exp06_case
from style import BLUE, GRID, INK, INK2, ORANGE, SURFACE, apply, save

U = [20, 35, 50, 75, 100]
R = [exp06("deepseek_v3", u, "gpu_equal_overheads") for u in U]
C = [exp06_case("deepseek_v3", u, "gpu_equal_overheads") for u in U]
gpu = [c["gpu_tok_s_per_kusd"] for c in C]                              # tokens/s per $1,000 -> per $1M below / 1e3
fit = [c["best"]["tok_s_per_kusd"] for c in C]
shr = [c["best"]["tok_s_per_kusd"] * c["model_correction"] for c in C]
for u, r, g, f, s in zip(U, R, gpu, fit, shr):
    close(f / g, r["per_usd"], 0.0006, f"as fitted ratio at {u}")
    close(s / g, r["symmetric_per_usd"], 0.0006, f"shared ratio at {u}")
# INVENTORY §2 EXP06: by speed, GPU-equal, as fitted / shared.
for u, r, (ef, es) in zip(U, R, [(1.30, 1.93), (1.01, 1.57), (0.83, 1.34), (0.71, 1.17), (0.70, 0.87)]):
    close(r["per_usd"], ef, 0.006, f"as fitted at {u}")
    close(r["symmetric_per_usd"], es, 0.006, f"shared at {u}")

apply()
fig, ax = plt.subplots(figsize=(17, 6.6))
x = np.arange(len(U))
W = 0.29
for xi, g, f, s in zip(x, gpu, fit, shr):     # values in thousands of tokens/s per $1M = tokens/s per $1,000
    ax.bar(xi - W, g, W * 0.92, color=ORANGE, zorder=3)
    ax.bar(xi, f, W * 0.92, color=BLUE, zorder=3)
    ax.bar(xi + W, s, W * 0.92, color=SURFACE, edgecolor=BLUE, lw=2.8, hatch="//", zorder=3)
    ax.text(xi, f + 3, f"{f / g:.2f}×", ha="center", va="bottom", fontsize=25, color=INK, weight="bold", zorder=5)
    ax.text(xi + W, max(s, f + 17) + 3, f"{s / g:.2f}×", ha="center", va="bottom", fontsize=24, color=BLUE, zorder=5)
ax.set_xticks(x, [str(u) for u in U])
ax.set_xlim(-0.6, len(U) - 0.4)
ax.set_ylim(0, max(shr + gpu) * 1.16)
ax.grid(axis="y", color=GRID, lw=1)
ax.set_xlabel("Per-user speed, output tokens/s per user")
ax.set_ylabel("Thousand tokens/s\nper $1M purchase price")
handles = [plt.Rectangle((0, 0), 1, 1, fc=ORANGE, label="HGX B300"),
           plt.Rectangle((0, 0), 1, 1, fc=BLUE, label="Chassis, as fitted (central)"),
           plt.Rectangle((0, 0), 1, 1, fc=SURFACE, ec=BLUE, lw=2.6, hatch="//", label="Chassis, shared speed-up")]
ax.legend(handles=handles, loc="upper right", ncol=1, fontsize=24, handlelength=1.4, labelspacing=0.3)
ax.text(0.995, 0.6, "labels: chassis ÷ B300", transform=ax.transAxes, ha="right", va="top", fontsize=24, color=INK2)
save(fig, "fig_speed")
