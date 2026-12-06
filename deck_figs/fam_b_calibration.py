"""fig_calibration (slide `method`): our step model's predicted vs measured time per output token on public GPU runs.

Data: results/EXP01/points.csv (calibration experiment 1; InferenceX public measurements [benchmark], model
model/gpu_step.py with the fit in results/EXP01/fit.json [model]). Rows: set = train (861 fitted), holdout_gb300 (83),
holdout_gptoss (276) = the 1,220 runs of the EXP01 note. The 242 holdout_qwen35 rows were added after the fit for the
RTX PRO 6000 anchor (tools/calibrate_gpu.py is_holdout) and are not part of the 1,220; they are left out here.
Error = |pred/meas - 1| on the larger side (exp|log(pred/meas)| - 1), the definition in tools/calibrate_gpu.py err_stats.
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_calibration.py
"""
import csv
import math
import statistics

import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

from fam_b_common import close
from style import GRID, INK, INK2, LIGHT, MUTED, ORANGE, RED, RES, SURFACE, apply, save

rows = list(csv.DictReader((RES / "EXP01" / "points.csv").open()))
SETS = {"train": "fitted", "holdout_gb300": "gb300", "holdout_gptoss": "gptoss"}
pts = {v: [(float(r["tpot_meas_ms"]), float(r["tpot_pred_ms"])) for r in rows if r["set"] == k] for k, v in SETS.items()}


def med_err(p):
    return statistics.median(math.expm1(abs(math.log(b / a))) for a, b in p)


err = {k: med_err(v) for k, v in pts.items()}
n = {k: len(v) for k, v in pts.items()}
# INVENTORY §2 EXP01: 1,220 rows = 861 fitted + 83 GB300 + 276 gpt-oss; held-out medians 7 % / 18 %, fitted 12 %.
assert (n["fitted"], n["gb300"], n["gptoss"]) == (861, 83, 276) and sum(n.values()) == 1220, n
close(err["gb300"], 0.07, 0.005, "GB300 held-out median error")
close(err["gptoss"], 0.18, 0.005, "gpt-oss held-out median error")
close(err["fitted"], 0.12, 0.005, "fitted median error")

apply()
fig, ax = plt.subplots(figsize=(9.5, 6.4))
lo, hi = 1.6, 200
band = 0.25          # the preregistered limit on the held-out median error (EXP01 "support threshold")
xs = [lo, 420]
ax.fill_between(xs, [x / (1 + band) for x in xs], [x * (1 + band) for x in xs], color=GRID, alpha=0.7, lw=0, zorder=0)
ax.plot(xs, xs, color=INK2, lw=2.0, zorder=1)
f = pts["fitted"]
ax.scatter([a for a, _ in f], [b for _, b in f], s=34, color=LIGHT, edgecolors="none", alpha=0.9, zorder=2)
g = pts["gptoss"]
ax.scatter([a for a, _ in g], [b for _, b in g], s=70, facecolors="none", edgecolors=ORANGE, linewidths=1.6, zorder=3)
h = pts["gb300"]
ax.scatter([a for a, _ in h], [b for _, b in h], s=110, color=ORANGE, edgecolors=SURFACE, linewidths=1.4, zorder=4)

ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(lo, hi)
ax.set_ylim(lo, 420)   # headroom above the data for the key (review r1 visual 13)
ticks = [2, 5, 10, 20, 50, 100]
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_locator(FixedLocator(ticks))
    axis.set_minor_locator(NullLocator())
    axis.set_major_formatter(lambda v, _: f"{v:g}")
ax.grid(color=GRID, lw=1)
ax.set_xlabel("Measured time per output token, ms (log scale)", fontsize=27)
ax.set_ylabel("Predicted time per output\ntoken, ms (log scale)", fontsize=27)

pct = lambda e: f"{100 * e:.0f} %"
BB = dict(fc="#FBFBF8", ec="none", pad=1)
y0, step = 400, 1.5
ax.text(1.8, y0, "Median error", color=INK, fontsize=24, va="top", fontweight="bold", bbox=BB, zorder=6)
ax.text(1.8, y0 / step, f"● GB300 DeepSeek-R1, held out: {pct(err['gb300'])}", color=ORANGE, fontsize=24, va="top", bbox=BB, zorder=6)
ax.text(1.8, y0 / step ** 2, f"○ gpt-oss-120b, held out: {pct(err['gptoss'])}", color=ORANGE, fontsize=24, va="top", bbox=BB, zorder=6)
ax.text(1.8, y0 / step ** 3, f"● Fitted, {n['fitted']} runs: {pct(err['fitted'])}", color=MUTED, fontsize=24, va="top", bbox=BB, zorder=6)
ax.text(185, 1.75, "grey band: ±25 %", color=INK2, fontsize=24, ha="right", va="bottom")
save(fig, "fig_calibration")
