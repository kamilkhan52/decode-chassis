"""fig_h100_check (whole-model calibration slide): the frozen step model against whole-model decode steps measured on one
H100 NVL with vLLM (experiment 16). Distinct from fig_calibration, which is the B300-family fit to public measured runs (EXP01).

Data: results/EXP16/analysis.json `cohorts` (loading as in deck_figs/h100_decode.py timing_chart):
- dense: cohort "original", model qwen3_8b (Qwen3-8B-FP8; 9 cells; the preregistered primary grid);
- mixture of experts: cohort "graph_no_min_tokens", model qwen3_30b_a3b (Qwen3-30B-A3B-FP8; 9 cells; the recovered grid).
Fields measured_ms [measured, Cashew H100 NVL, vLLM 0.8.5.post1] and predicted_ms [model, model/gpu_step.py at b0ce6ea with
the EXP01 fit, no refit]; err = predicted / measured - 1. Target `max_median_error` (0.15) from the same file.
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_h100_check.py
"""
import json
import statistics

import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

from fam_b_common import close
from style import GRID, INK, INK2, ORANGE, RED, RES, SURFACE, apply, save

data = json.loads((RES / "EXP16" / "analysis.json").read_text())
cohorts = data["cohorts"]
SERIES = {"dense": ("original", "qwen3_8b"), "moe": ("graph_no_min_tokens", "qwen3_30b_a3b")}
pts = {k: [r for r in cohorts[c]["rows"] if r["model"] == m] for k, (c, m) in SERIES.items()}
med = {k: statistics.median(abs(r["predicted_ms"] / r["measured_ms"] - 1) for r in v) for k, v in pts.items()}
target = data["max_median_error"]
# EXP16 note / task brief: median absolute error 53.4 % dense, 46.1 % MoE, target 15 %, every prediction too fast.
assert len(pts["dense"]) == 9 and len(pts["moe"]) == 9, {k: len(v) for k, v in pts.items()}
close(med["dense"], 0.534, 0.0005, "dense median abs error")
close(med["moe"], 0.461, 0.0005, "MoE median abs error")
for k, (c, m) in SERIES.items():
    close(med[k], cohorts[c]["summaries"][m]["median_abs_err"], 1e-9, f"{k} median vs file summary")
close(target, 0.15, 1e-9, "target")
assert all(r["predicted_ms"] < r["measured_ms"] for v in pts.values() for r in v), "a prediction is not optimistic"

apply()
fig, ax = plt.subplots(figsize=(9.5, 6.4))
lo, hi = 2.0, 60
xs = [lo, hi]
ax.fill_between(xs, [x * (1 - target) for x in xs], [x * (1 + target) for x in xs], color=GRID, alpha=0.75, lw=0,
                zorder=0)
ax.plot(xs, xs, color=INK2, lw=2.0, zorder=1)
d, m = pts["dense"], pts["moe"]
ax.scatter([r["measured_ms"] for r in d], [r["predicted_ms"] for r in d], s=240, color=ORANGE, edgecolors=SURFACE,
           linewidths=2, zorder=8)
ax.scatter([r["measured_ms"] for r in m], [r["predicted_ms"] for r in m], s=210, marker="D", facecolors=SURFACE,
           edgecolors=ORANGE, linewidths=2.6, zorder=7)   # above the legend panel

ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(lo, hi)
ax.set_ylim(lo, hi)
ticks = [2, 5, 10, 20, 50]
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_locator(FixedLocator(ticks))
    axis.set_minor_locator(NullLocator())
    axis.set_major_formatter(lambda v, _: f"{v:g}")
ax.grid(color=GRID, lw=1)
ax.set_xlabel("Measured decode step, ms (log scale)")
ax.set_ylabel("Predicted decode step,\nms (log scale)")

BB = dict(fc="#FBFBF8", ec="none", pad=1)
y0, step = 56, 1.27
ax.text(2.15, y0, "Separate check, not the B300 fit:", color=INK, fontsize=24, va="top", fontweight="bold", bbox=BB, zorder=6)
ax.text(2.15, y0 / step, "one H100 NVL, vLLM; median error", color=INK2, fontsize=24, va="top", bbox=BB, zorder=6)
ax.text(2.15, y0 / step ** 2, f"● Qwen3-8B, dense: {100 * med['dense']:.1f} %", color=ORANGE, fontsize=24, va="top", bbox=BB, zorder=6)
ax.text(2.15, y0 / step ** 3, f"◇ Qwen3-30B-A3B, MoE: {100 * med['moe']:.1f} %", color=ORANGE, fontsize=24,
        va="top", bbox=BB, zorder=6)
leg = [t for t in ax.texts]
leg.append(ax.text(2.15, y0 / step ** 4, f"all predicted too short; target {100 * target:.0f} %", color=RED, fontsize=24, va="top", bbox=BB, zorder=6))
# r2 visual R4: one solid panel behind the whole text block so the diagonal and band never show between lines
fig.tight_layout()
fig.canvas.draw()
from matplotlib.transforms import Bbox
from matplotlib.patches import Rectangle
bb = Bbox.union([t.get_window_extent() for t in leg]).transformed(ax.transAxes.inverted())
ax.add_patch(Rectangle((bb.x0 - 0.01, bb.y0 - 0.012), bb.width + 0.02, bb.height + 0.02, transform=ax.transAxes,
                       fc="#FBFBF8", ec="none", zorder=5.5))
ax.text(57, 2.15, f"grey band: ±{100 * target:.0f} %", color=INK2, fontsize=24, ha="right", va="bottom")
save(fig, "fig_h100_check", tight=False)
