"""fig_models (slide `models`): output tokens/s per $1M of purchase price for the HGX B300 and the chassis, six models
at 35 tokens/s per user, setting gpu_equal_overheads. Bars, one quantity on one (log) axis (Kamil, 6 Dec 2026: no
ratio axes); chassis ÷ B300 ratios appear only as bar labels.

Data [model]: results/EXP06/run/analysis.csv (rows setting=gpu_equal_overheads, tok_s_user=35) and the matching case
files results/EXP06/run/cases/<model>_<prec>_35_gpu_equal_overheads.json (unrounded chassis tokens/s and GPU price).
Definitions (tools/exp04_analyze.py `ratios`):
  B300 tokens/s     = analysis.csv gpu_tok_s. DeepSeek-R1: measured frontier (gpu_source "measured+model"). Others:
                      our model raised by a measured ÷ model factor (DeepSeek-R1's 1.55; Qwen3.5 its own GB300 2.59),
                      the GPU-favourable rule (gpu_source "model only").
  B300 price        = tools/run_exp02.py GPU_PRICE["mid"] ($425k), also stored as gpu_price_usd in each case file.
  chassis tokens/s  = case best.tok_s (= analysis.csv throughput × gpu_tok_s); chassis price = price_usd.
  shared speed-up   = chassis tokens/s × gpu_factor (DeepSeek-R1's B300 measured ÷ model, 1.55), the basis of
                      symmetric_per_usd.
Checks: recomputed chassis ÷ B300 equals per_usd and symmetric_per_usd to 3 decimals.
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_models.py
"""
import json
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, NullLocator

from fam_b_common import MODEL_NAMES, exp06_rows
from style import BLUE, BLUE_L, GRID, INK, INK2, MUTED, REPO, RES, SURFACE, apply, save

sys.path.insert(0, str(REPO / "tools"))
from run_exp02 import GPU_PRICE  # noqa: E402

ATTN = {"deepseek_v3": "MLA", "kimi_k2": "MLA", "qwen3_235b": "grouped-query", "qwen35_397b": "hybrid",
        "gpt_oss_120b": "grouped-query", "llama31_70b": "grouped-query"}
GREY, GREY_D = "#a9a8a0", "#6f6e68"
order = ["deepseek_v3", "kimi_k2", "llama31_70b", "qwen35_397b", "qwen3_235b", "gpt_oss_120b"]

rows = {r["model"]: r for r in exp06_rows() if r["setting"] == "gpu_equal_overheads" and r["tok_s_user"] == 35}
assert set(rows) == set(order), set(rows)
gp = GPU_PRICE["mid"]
assert gp == 425e3, gp

# Shared speed-up factor: DeepSeek-R1's measured ÷ model B300 factor at 35 tok/s/user, unrounded from its case file
# (the csv gpu_factor is rounded to 3 decimals); exp04_analyze applies it to every model.
SYM = json.loads((RES / "EXP06/run/cases/deepseek_v3_fp4_35_gpu_equal_overheads.json").read_text())["model_correction"]
vals = {}
for k in order:
    r = rows[k]
    (case_path,) = list((RES / "EXP06" / "run" / "cases").glob(f"{k}_*_35_gpu_equal_overheads.json"))
    c = json.loads(case_path.read_text())
    assert c["gpu_price_usd"] == gp, (k, c["gpu_price_usd"])
    b = c["best"]
    assert b["price_usd"] == r["price_usd"], k
    sym = SYM
    assert abs(sym - r["gpu_factor"]) < 5e-4, (k, sym, r["gpu_factor"])
    gpu = r["gpu_tok_s"] / gp * 1e6                     # tokens/s per $1M of purchase price
    ch = b["tok_s"] / b["price_usd"] * 1e6
    sh = b["tok_s"] * sym / b["price_usd"] * 1e6
    assert abs(b["tok_s"] / r["gpu_tok_s"] - r["throughput"]) < 5e-4, k
    assert round(ch / gpu, 3) == round(r["per_usd"], 3), (k, ch / gpu, r["per_usd"])
    assert round(sh / gpu, 3) == round(r["symmetric_per_usd"], 3), (k, sh / gpu, r["symmetric_per_usd"])
    vals[k] = dict(gpu=gpu, ch=ch, sh=sh, measured=r["gpu_source"] == "measured+model")
    print(f"{k:14s} B300 {gpu:9.0f}  chassis {ch:9.0f} ({ch / gpu:.3f}x)  shared {sh:9.0f} ({sh / gpu:.3f}x)  "
          f"{r['gpu_source']}")
assert vals["deepseek_v3"]["measured"] and not any(vals[k]["measured"] for k in order[1:])


apply()
fig, ax = plt.subplots(figsize=(17, 5.8))
w = 0.305
for i, k in enumerate(order):
    v = vals[k]
    xs = [i - w, i, i + w]
    ax.bar(xs[0], v["gpu"], w, color=GREY if v["measured"] else SURFACE, edgecolor=GREY_D, lw=2,
           hatch=None if v["measured"] else "//", zorder=2)
    ax.bar(xs[1], v["ch"], w, color=BLUE, edgecolor=BLUE, lw=2, zorder=2)
    ax.bar(xs[2], v["sh"], w, color=BLUE_L, edgecolor=BLUE, lw=2, zorder=2)
    # as-fitted label inside the top of its bar (white), shared label above its bar: no label overlaps a neighbour
    ax.text(xs[1], v["ch"] / 1.08, f"{v['ch'] / v['gpu']:.2f}×", ha="center", va="top", fontsize=19, color="white",
            fontweight="bold")
    ax.text(xs[2], v["sh"] * 1.07, f"{v['sh'] / v['gpu']:.2f}×", ha="center", va="bottom", fontsize=19, color=BLUE)

ax.set_yscale("log")
ax.set_ylim(2.5e4, 6e6)
ticks = [3e4, 1e5, 3e5, 1e6, 3e6]
ax.yaxis.set_major_locator(FixedLocator(ticks))
ax.yaxis.set_minor_locator(NullLocator())
ax.set_yticklabels(["30k", "100k", "300k", "1M", "3M"])
ax.grid(axis="y", color=GRID, lw=1)
ax.set_ylabel("Output tokens/s\nper $1M purchase price", fontsize=22, linespacing=1.15)
ax.tick_params(axis="y", labelsize=22)
ax.set_xticks(range(len(order)), [f"{MODEL_NAMES[k]}\n{ATTN[k]}" for k in order], fontsize=22, color=INK)
ax.tick_params(axis="x", length=0)
ax.set_xlim(-0.5, len(order) - 0.5)
handles = [Patch(fc=GREY, ec=GREY_D, lw=2, label="HGX B300, measured"),
           Patch(fc=SURFACE, ec=GREY_D, lw=2, hatch="//", label="HGX B300, modelled"),
           Patch(fc=BLUE, ec=BLUE, label="Chassis, as fitted"),
           Patch(fc=BLUE_L, ec=BLUE, lw=2, label="Chassis, shared speed-up")]
ax.legend(handles=handles, ncol=4, loc="upper left", bbox_to_anchor=(0.0, 1.0), fontsize=20, handlelength=1.4,
          columnspacing=1.2, handletextpad=0.5, borderaxespad=0.2)
ax.text(0.012, 0.84, "Labels on chassis bars: chassis ÷ HGX B300 of the same model", transform=ax.transAxes,
        ha="left", va="top", fontsize=19, color=MUTED, style="italic")
save(fig, "fig_models")
