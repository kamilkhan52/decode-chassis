"""fig_models (slide `models`): output tokens/s per $1M of purchase price for the HGX B300 and the chassis, six models
at 35 tokens/s per user, setting gpu_equal_overheads. Six small panels, one per model, each a
linear axis from 0 (its own scale); chassis ÷ B300 ratios appear only as bar labels (Kamil, 6 Dec 2026: no ratio axes;
round-16 review: no log axis with bars). Dashed tick: the preregistered 1.5x support bar, 1.5 x the B300 bar.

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
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator

from fam_b_common import MODEL_NAMES, exp06_rows
from style import BLUE, BLUE_L, GRID, INK, INK2, MUTED, ORANGE, RED, REPO, RES, SURFACE, apply, save

sys.path.insert(0, str(REPO / "tools"))
from run_exp02 import GPU_PRICE  # noqa: E402

ATTN = {"deepseek_v3": "MLA", "kimi_k2": "MLA", "qwen3_235b": "grouped-query", "qwen35_397b": "hybrid",
        "gpt_oss_120b": "grouped-query", "llama31_70b": "grouped-query"}
# Preregistered support bar: >= 1.5x tokens/s per dollar (experiments/EXP06_symmetric_recalibration.md, line 58).
SUPPORT = 1.5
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
    vals[k] = dict(gpu=gpu, ch=ch, sh=sh, measured=r["gpu_source"] == "measured+model",
                   calib=r["gpu_tok_s"] / c["gpu_model_tok_s"])
    print(f"{k:14s} B300 {gpu:9.0f}  chassis {ch:9.0f} ({ch / gpu:.3f}x)  shared {sh:9.0f} ({sh / gpu:.3f}x)  "
          f"{r['gpu_source']}")
assert vals["deepseek_v3"]["measured"] and not any(vals[k]["measured"] for k in order[1:])


assert all(abs(vals[k]["calib"] - SYM) < 1e-3 for k in order if k != "qwen35_397b"), {k: vals[k]["calib"] for k in order}
QF = vals["qwen35_397b"]["calib"]          # Qwen3.5's own GB300 factor (results/EXP03/frontier_factors.csv, 2.59)
assert abs(QF - 2.59) < 0.01, QF
# EXP56 (12 Dec 2026): Qwen3.5 is mixture-of-experts, so our B300 model now gets expert-parallel layouts (30,875 -> 43,900
# tok/s per server) and its GB300 factor is read inside the measured range only (2.59 -> 1.70); the B300 reference falls
# to 0.933x the stored value (results/EXP56/hygiene.json). The chassis side is unchanged.
H56 = json.loads((RES / "EXP56/hygiene.json").read_text())
S56 = H56["evaluator"]["new_over_old"]
assert abs(vals["qwen35_397b"]["gpu"] * gp / 1e6 - H56["evaluator"]["old"]) < 1, (vals["qwen35_397b"]["gpu"], H56["evaluator"]["old"])
vals["qwen35_397b"]["gpu"] *= S56
QF_NEW = H56["evaluator"]["qwen_factors_new"]["35"]
print(f"EXP56: Qwen3.5 B300 x {S56:.3f}; factor {QF:.2f} -> {QF_NEW:.2f}; ratios "
      f"{vals['qwen35_397b']['ch'] / vals['qwen35_397b']['gpu']:.3f} / {vals['qwen35_397b']['sh'] / vals['qwen35_397b']['gpu']:.3f}")


def kfmt(v, _=None):
    if v == 0:
        return "0"
    return f"{v / 1e6:g}M" if v >= 1e6 else f"{v / 1e3:g}k"


apply()
fig, axes = plt.subplots(1, len(order), figsize=(17, 5.8))
fs = 19                                    # 19 pt at 200 dpi, shown at half size = 26 px on the slide
for ax, k in zip(axes, order):
    v = vals[k]
    ax.bar(0, v["gpu"], 0.86, color=ORANGE if v["measured"] else SURFACE, edgecolor=ORANGE, lw=2.5,
           hatch=None if v["measured"] else "//", zorder=2)
    ax.bar(1, v["ch"], 0.86, color=BLUE, edgecolor=BLUE, lw=2.5, zorder=2)
    ax.bar(2, v["sh"], 0.86, color=BLUE_L, edgecolor=BLUE, lw=2.5, zorder=2)
    top = max(v["sh"], SUPPORT * v["gpu"]) * 1.2
    ax.set_ylim(0, top)
    ax.hlines(SUPPORT * v["gpu"], 0.5, 2.5, colors=RED, lw=3, linestyles=(0, (4, 2.5)), zorder=3)
    line = SUPPORT * v["gpu"]
    for x, y, col, wt in ((1, v["ch"], BLUE, "bold"), (2, v["sh"], BLUE, "normal")):
        base = y + top * 0.015
        if base - top * 0.03 < line < base + top * 0.10:   # label would sit on the dashed tick: lift it above
            base = line + top * 0.02
        if wt == "bold":   # r29: "as fitted" label inside the solid bar top, so it never straddles two bars
            ax.text(x, y - top * 0.03, f"{y / v['gpu']:.2f}×", ha="center", va="top", fontsize=fs, color="white", rotation=90, zorder=4)
        else:
            ax.text(x, base, f"{y / v['gpu']:.2f}×", ha="center", va="bottom", fontsize=fs, color=col, zorder=4)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=2, steps=[1, 2, 5, 10]))
    ax.yaxis.set_major_formatter(FuncFormatter(kfmt))
    ax.tick_params(axis="y", labelsize=fs, pad=3)
    ax.set_xticks([])
    ax.set_xlim(-0.55, 2.55)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_title(f"{MODEL_NAMES[k]}\n{ATTN[k]}", fontsize=fs + 1, color=INK, linespacing=1.1, pad=8)
fig.supylabel("Output tokens/s per $1M\nof purchase price", fontsize=fs, x=0.012, linespacing=1.15)
row1 = [Patch(fc=ORANGE, ec=ORANGE, lw=2, label="HGX B300, measured"),
        Patch(fc=SURFACE, ec=ORANGE, lw=2, hatch="//",
              label=f"HGX B300, our model × measured calibration ({SYM:.2f}; Qwen3.5 its own {QF_NEW:.2f})")]
row2 = [Patch(fc=BLUE, ec=BLUE, label="Chassis, as fitted"),
        Patch(fc=BLUE_L, ec=BLUE, lw=2, label=f"Chassis, shared speed-up (also × {SYM:.2f})"),
        Line2D([], [], color=RED, lw=3, ls=(0, (4, 2.5)), label=f"{SUPPORT:g}× B300: support bar")]
kw = dict(fontsize=fs, handlelength=1.5, columnspacing=1.4, handletextpad=0.5, frameon=False, loc="upper left")
fig.legend(handles=row1, ncol=2, bbox_to_anchor=(0.06, 1.0), **kw)
fig.legend(handles=row2, ncol=3, bbox_to_anchor=(0.06, 0.925), **kw)
fig.tight_layout(rect=(0.035, 0, 1, 0.84), w_pad=1.2)
save(fig, "fig_models", tight=False)
