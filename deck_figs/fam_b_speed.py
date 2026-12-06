"""fig_speed (slide `speed`): DeepSeek-R1 chassis ÷ HGX B300 tokens/s per purchase $ against per-user speed, GPU-equal
overheads, as fitted and with the GPU's measured ÷ model factor shared.

Data: results/EXP06/run/analysis.csv rows model=deepseek_v3, setting=gpu_equal_overheads, tok_s_user 20/35/50/75/100;
fields per_usd (as fitted), symmetric_per_usd (shared speed-up), throughput, symmetric_throughput [model].
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_speed.py
"""
import matplotlib.pyplot as plt

from fam_b_common import close, exp06
from style import BLUE, GRID, INK2, RED, SURFACE, apply, save

U = [20, 35, 50, 75, 100]
R = [exp06("deepseek_v3", u, "gpu_equal_overheads") for u in U]
fit = [r["per_usd"] for r in R]
shr = [r["symmetric_per_usd"] for r in R]
# INVENTORY §2 EXP06: by speed, GPU-equal, as fitted / shared.
for u, f, s, (ef, es) in zip(U, fit, shr, [(1.30, 1.93), (1.01, 1.57), (0.83, 1.34), (0.71, 1.17), (0.70, 0.87)]):
    close(f, ef, 0.006, f"as fitted at {u}")
    close(s, es, 0.006, f"shared at {u}")

apply()
fig, ax = plt.subplots(figsize=(17, 6.0))
ax.axhline(1.0, color=INK2, lw=2.0, zorder=1)
ax.axhline(1.5, color=RED, lw=2.2, ls=(0, (5, 3)), zorder=1)
ax.text(15.5, 1.53, "support bar 1.5×", color=RED, fontsize=24, ha="left", va="bottom")
ax.text(15.5, 0.97, "parity", color=INK2, fontsize=24, ha="left", va="top")
ax.plot(U, shr, color=BLUE, lw=3.0, ls=(0, (4, 2.5)), zorder=2)
ax.scatter(U, shr, s=230, facecolors=SURFACE, edgecolors=BLUE, linewidths=3, zorder=3)
ax.plot(U, fit, color=BLUE, lw=3.5, zorder=2)
ax.scatter(U, fit, s=260, color=BLUE, edgecolors=SURFACE, linewidths=2, zorder=4)
for u, f, s in zip(U, fit, shr):
    ax.text(u + 1.6, s + (0.05 if u < 100 else -0.02), f"{s:.2f}×", color=BLUE, fontsize=24, ha="left",
            va="bottom" if u < 100 else "top")
    ax.text(u, f - 0.08, f"{f:.2f}×", color=BLUE, fontsize=24, ha="center", va="top", fontweight="bold")
ax.text(69, 1.33, "shared speed-up", color=BLUE, fontsize=26, ha="center", va="bottom")
ax.text(62, 0.6, "as fitted (central)", color=BLUE, fontsize=26, ha="center", va="top", fontweight="bold")

ax.set_xlim(14, 108)
ax.set_ylim(0.35, 2.15)
ax.set_xticks(U, [str(u) for u in U])
ax.set_yticks([0.5, 1.0, 1.5, 2.0], ["0.5×", "1.0×", "1.5×", "2.0×"])
ax.grid(axis="y", color=GRID, lw=1)
ax.set_xlabel("Per-user speed, output tokens/s per user")
ax.set_ylabel("Tokens/s per purchase $,\nchassis ÷ HGX B300")
save(fig, "fig_speed")
