"""fig_models (slide `models`): chassis ÷ HGX B300 tokens/s per purchase $ for six models at 35 tok/s per user,
GPU-equal overheads, as fitted and with the shared GPU error.

Data: results/EXP06/run/analysis.csv rows setting=gpu_equal_overheads, tok_s_user=35; fields per_usd, symmetric_per_usd,
gpu_source ("measured+model" for DeepSeek-R1 only, "model only" for the rest) [model]. Attention type from
data/workloads.yaml names (MLA for DeepSeek and Kimi; grouped-query for the rest; Qwen3.5 hybrid).
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_models.py
"""
import matplotlib.pyplot as plt

from fam_b_common import MODEL_NAMES, close, exp06_rows
from style import BLUE, GRID, INK, INK2, MUTED, RED, SURFACE, apply, save

ATTN = {"deepseek_v3": "MLA", "kimi_k2": "MLA", "qwen3_235b": "grouped-query", "qwen35_397b": "hybrid",
        "gpt_oss_120b": "grouped-query", "llama31_70b": "grouped-query"}
rows = {r["model"]: r for r in exp06_rows() if r["setting"] == "gpu_equal_overheads" and r["tok_s_user"] == 35}
assert set(rows) == set(MODEL_NAMES), set(rows)
# INVENTORY §2 EXP06 "Other models (GPU-equal, as fitted / shared)" and the R1 headline.
for k, (f, s) in {"deepseek_v3": (1.01, 1.57), "kimi_k2": (0.76, 1.17), "qwen3_235b": (1.47, 2.27),
                  "gpt_oss_120b": (1.95, 3.01), "llama31_70b": (0.94, 1.46), "qwen35_397b": (1.33, 2.06)}.items():
    close(rows[k]["per_usd"], f, 0.006, f"{k} as fitted")
    close(rows[k]["symmetric_per_usd"], s, 0.006, f"{k} shared")
assert rows["deepseek_v3"]["gpu_source"] == "measured+model"
assert all(rows[k]["gpu_source"] == "model only" for k in rows if k != "deepseek_v3")

order = ["deepseek_v3", "kimi_k2", "llama31_70b", "qwen35_397b", "qwen3_235b", "gpt_oss_120b"]   # MLA first, then by ratio
apply()
fig, ax = plt.subplots(figsize=(17, 6.0))
ax.axvline(1.0, color=INK2, lw=2.0, zorder=1)
ax.axvline(1.5, color=RED, lw=2.2, ls=(0, (5, 3)), zorder=1)
for i, k in enumerate(order):
    r = rows[k]
    y = i
    measured = r["gpu_source"] != "model only"
    ax.plot([r["per_usd"], r["symmetric_per_usd"]], [y, y], color=BLUE, lw=3, alpha=0.5, zorder=2)
    ax.scatter([r["symmetric_per_usd"]], [y], s=230, facecolors=SURFACE, edgecolors=BLUE, linewidths=2.8, zorder=3)
    ax.scatter([r["per_usd"]], [y], s=300, color=BLUE, edgecolors=SURFACE, linewidths=2, zorder=4)
    ax.text(r["per_usd"] - 0.05, y, f"{r['per_usd']:.2f}×", color=BLUE, fontsize=24, ha="right", va="center",
            fontweight="bold", bbox=dict(fc=SURFACE, ec="none", pad=0.5), zorder=5)
    up = 1.0 < r["symmetric_per_usd"] < 1.5   # a label right of the marker would run into the 1.5x bar: put it above
    ax.text(r["symmetric_per_usd"] + ((0.02 if r["symmetric_per_usd"] > 1.35 else 0) if up else 0.05), y - (0.42 if up else 0), f"{r['symmetric_per_usd']:.2f}×",
            color=BLUE, fontsize=24, ha=("right" if r["symmetric_per_usd"] > 1.35 else "center") if up else "left", va="center", bbox=dict(fc="#FBFBF8", ec="none", pad=1),
            zorder=5)
    ax.text(1.025, y, "measured" if measured else "modelled only", transform=ax.get_yaxis_transform(), color=INK, fontsize=24,
            ha="left", va="center", fontweight="bold" if measured else "normal")

ax.set_yticks(range(len(order)), [f"{MODEL_NAMES[k]} ({ATTN[k]})" for k in order])
ax.tick_params(axis="y", length=0, labelcolor=INK)
ax.set_ylim(len(order) - 0.4, -1.1)
ax.set_xlim(0.36, 3.42)
ax.set_xticks([0.5, 1.0, 1.5, 2.0, 2.5, 3.0], ["0.5×", "1.0×", "1.5×", "2.0×", "2.5×", "3.0×"])
ax.grid(axis="x", color=GRID, lw=1)
ax.spines["left"].set_visible(False)
ax.text(1.025, -0.85, "GPU side", color=INK2, fontsize=24, ha="left", va="center", style="italic",
        transform=ax.get_yaxis_transform())
ax.text(1.0, -0.85, "parity", color=INK2, fontsize=24, ha="center", va="center", backgroundcolor=SURFACE)
ax.text(1.53, -0.85, "1.5× bar", color=RED, fontsize=24, ha="left", va="center", backgroundcolor=SURFACE)
ax.set_xlabel("Tokens/s per purchase $, chassis ÷ HGX B300   (● as fitted, ○ shared speed-up)")
save(fig, "fig_models")
