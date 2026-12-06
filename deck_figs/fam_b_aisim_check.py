"""fig_aisim_check (slide `baseline`): NVIDIA AI Simulate and our step model against 13 measured B300 runs.

Data: results/EXP12/part_a.json (experiment 12, part A) `rows` with lengths == "measured" (the cohort the EXP12 note
quotes: AISim 5.6 %, ours 12.1 %, ours worst -35 %), fields measured_ms, aisim_ms, ours_ms, tp, conc; `summary.measured`.
Measured points: InferenceX B300, DeepSeek-R1-0528 FP4, SGLang, aggregated, 8k in / 1k out, no MTP [benchmark];
AISim 0.15.0 nightly [sim]; our model = EXP01 fit [model]. Error = pred/meas - 1.
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_aisim_check.py
"""
import json
import statistics

import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

from fam_b_common import close
from style import GRID, INK, INK2, ORANGE, RES, SURFACE, apply, save

d = json.loads((RES / "EXP12" / "part_a.json").read_text())
rows = [r for r in d["rows"] if r["lengths"] == "measured"]
err_ai = [r["aisim_ms"] / r["measured_ms"] - 1 for r in rows]
err_us = [r["ours_ms"] / r["measured_ms"] - 1 for r in rows]
med_ai = statistics.median(abs(e) for e in err_ai)
med_us = statistics.median(abs(e) for e in err_us)
worst_us = min(err_us, key=lambda e: -abs(e))
# INVENTORY §2 EXP12: 13 points; AISim median 5.6 %; ours 12.1 %, worst -35 %.
assert len(rows) == 13
close(med_ai, 0.056, 0.0005, "AISim median abs error")
close(med_us, 0.121, 0.0005, "our median abs error")
close(worst_us, -0.35, 0.005, "our worst error")
close(med_ai, d["summary"]["measured"]["aisim_median_abs_err"], 1e-9, "AISim median vs file summary")
close(med_us, d["summary"]["measured"]["ours_median_abs_err"], 1e-9, "our median vs file summary")

apply()
fig, ax = plt.subplots(figsize=(9.5, 6.4))
lo, hi = 4.0, 62
xs = [lo, hi]
ax.fill_between(xs, [x / 1.2 for x in xs], [x * 1.2 for x in xs], color=GRID, alpha=0.7, lw=0, zorder=0)
ax.plot(xs, xs, color=INK2, lw=2.0, zorder=1)
m = [r["measured_ms"] for r in rows]
ax.scatter(m, [r["ours_ms"] for r in rows], s=190, marker="D", facecolors=SURFACE, edgecolors=INK2, linewidths=2.4,
           zorder=3)
ax.scatter(m, [r["aisim_ms"] for r in rows], s=260, color=ORANGE, edgecolors=SURFACE, linewidths=2, zorder=4)

ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlim(lo, hi)
ax.set_ylim(lo, hi)
ticks = [5, 10, 20, 50]
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_locator(FixedLocator(ticks))
    axis.set_minor_locator(NullLocator())
    axis.set_major_formatter(lambda v, _: f"{v:g}")
ax.grid(color=GRID, lw=1)
ax.set_xlabel("Measured time per output token, ms (log scale)")
ax.set_ylabel("Predicted, ms (log scale)")

y0, step = 56, 1.24
ax.text(4.3, y0, "Median error, 13 B300 runs", color=INK, fontsize=24, va="top", fontweight="bold")
ax.text(4.3, y0 / step, f"● NVIDIA AI Simulate: {100 * med_ai:.1f} %", color=ORANGE, fontsize=24, va="top")
ax.text(4.3, y0 / step ** 2, f"◇ Our step model: {100 * med_us:.0f} %", color=INK2, fontsize=24, va="top")
w = min(rows, key=lambda r: r["ours_ms"] / r["measured_ms"])
ax.annotate(f"ours \u2212{abs(100 * worst_us):.0f} %\nat {w['conc']} users", (w["measured_ms"], w["ours_ms"]),
            xytext=(w["measured_ms"] * 1.02, w["ours_ms"] * 0.42), ha="right", va="center", fontsize=24, color=INK2,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=1.4))
ax.text(58, 4.3, "grey band: ±20 %, the pass mark", color=INK2, fontsize=24, ha="right", va="bottom")
save(fig, "fig_aisim_check")
