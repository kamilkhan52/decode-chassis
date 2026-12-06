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
# Part C (post hoc, EXP12 note): AISim vs the measured large-batch Dynamo + TensorRT-LLM 1.4.0rc2 B300 points.
pc = [r for r in json.loads((RES / "EXP12" / "part_b_c.json").read_text())["part_c_post_hoc"]
      if r["backend"] == "trtllm" and r["version"] == "1.4.0rc2" and r["batch_total"] > 900]
slow = sorted(r["aisim_ms"] / r["measured_ms"] - 1 for r in pc)
assert len(pc) == 2, pc
close(slow[0], 0.27, 0.005, "AISim large-batch low")
close(slow[-1], 0.30, 0.005, "AISim large-batch high")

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
ax.set_ylabel("Predicted time per output\ntoken, ms (log scale)")

y0, step = 56, 1.24
ax.text(4.3, y0, "Median error, 13 B300 runs", color=INK, fontsize=24, va="top", fontweight="bold")
ax.text(4.3, y0 / step, f"● NVIDIA AI Simulate: {100 * med_ai:.1f} %", color=ORANGE, fontsize=24, va="top")
ax.text(4.3, y0 / step ** 2, f"◇ Ours: {100 * med_us:.0f} % (worst \u2212{abs(100 * worst_us):.0f} %)", color=INK2, fontsize=24, va="top")
ax.text(58, 4.3, "grey band: ±20 %, the pass mark", color=INK2, fontsize=24, ha="right", va="bottom")
ax.text(58, 5.5, f"Large-batch TensorRT-LLM\nruns (batch {min(r['batch_total'] for r in pc):,.0f}–"
        f"{max(r['batch_total'] for r in pc):,.0f}): AISim\nitself {100 * slow[0]:.0f}–{100 * slow[-1]:.0f} % slow, "
        "not plotted", color=INK2, fontsize=24, ha="right", va="bottom", style="italic")
save(fig, "fig_aisim_check")
