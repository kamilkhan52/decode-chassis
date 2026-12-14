"""fig_serving (slide 19, serving): serving-adjusted ratio on four real request traces, DeepSeek-R1 only (Qwen3 moved to\nfig_qwen_replay, round 1). Only the B300 is charged for uneven attention groups in these R1 replays.

Serving-adjusted ratio = chassis factor ÷ B300 factor, where each side's factor is its goodput on the trace ÷ its own
steady-state goodput (AISim replay, no MTP, median TPOT <= 28.6 ms). It multiplies a steady-state chassis ÷ B300 ratio.
DeepSeek-R1: results/EXP13/part_b.json (Mooncake conv/tool: serving_adjusted_ratio, custom_v4.serving_adjusted_ratio)
and results/EXP15/part_b.json (Bailian Trace A / Coder: adjusted.gddr7_exp10_r1, adjusted.custom_v4_r1).
Qwen3-235B: results/EXP17/part_b.json: adjusted.{gddr7_qwen3,custom_qwen3} (as preregistered; B300 with attention data
parallelism pays imbalance across its 8 attention groups, the chassis replay cannot charge it) and
the EXP20 paired replay (both the chassis and the B300 wait for their busiest attention group): results/EXP20/analysis.json
(Mooncake conv/tool) updated with results/EXP20/bailian_extended/analysis.json (longer Bailian windows), field
traces[t][design].slowest.adjustment; faint = misses the half-window rule (gpu_qualified and slowest.trace/mean.qualified).
experiments/EXP17_serving_replay_qwen3.md, experiments/EXP20_*.md. (Updated 2026-12-06 by family E: the EXP20 paired
replay replaces the superseded post-hoc TP8 like-for-like diagnostic 0.88–1.06.)
Usage: cd deck_figs && python3 -B fam_c_serving.py
"""
import json

from style import apply, save, BLUE, ORANGE, VIOLET, INK, INK2, MUTED, GRID, LIGHT, SURFACE, RES
import matplotlib.pyplot as plt

TR = [("conv", "Mooncake\nchat"), ("tool", "Mooncake\ntools"), ("bltraceA", "Bailian\nchat"), ("blcoder", "Bailian\ncoding")]
e13 = json.loads((RES / "EXP13" / "part_b.json").read_text())
e15 = json.loads((RES / "EXP15" / "part_b.json").read_text())
e17 = json.loads((RES / "EXP17" / "part_b.json").read_text())

r1 = {"conv": (e13["conv"]["serving_adjusted_ratio"], e13["conv"]["custom_v4"]["serving_adjusted_ratio"]),
      "tool": (e13["tool"]["serving_adjusted_ratio"], e13["tool"]["custom_v4"]["serving_adjusted_ratio"]),
      "bltraceA": (e15["bltraceA"]["adjusted"]["gddr7_exp10_r1"], e15["bltraceA"]["adjusted"]["custom_v4_r1"]),
      "blcoder": (e15["blcoder"]["adjusted"]["gddr7_exp10_r1"], e15["blcoder"]["adjusted"]["custom_v4_r1"])}
q_pre = {k: (e17[k]["adjusted"]["gddr7_qwen3"], e17[k]["adjusted"]["custom_qwen3"]) for k, _ in TR}
e20 = json.loads((RES / "EXP20" / "analysis.json").read_text())["traces"]
e20.update(json.loads((RES / "EXP20" / "bailian_extended" / "analysis.json").read_text())["traces"])
q_l4l = {k: (e20[k]["gddr7_qwen3"]["slowest"]["adjustment"], e20[k]["custom_qwen3"]["slowest"]["adjustment"]) for k, _ in TR}
q_ok = {k: tuple(e20[k]["gpu_qualified"] and e20[k][d]["slowest"]["trace"]["qualified"]
                 and e20[k][d]["slowest"]["mean"]["qualified"] for d in ("gddr7_qwen3", "custom_qwen3")) for k, _ in TR}

# Values INVENTORY / the experiment notes quote
assert [round(r1[k][0], 3) for k in ("conv", "tool")] == [1.093, 1.064]            # EXP13 GDDR7
assert [round(r1[k][1], 3) for k in ("conv", "tool")] == [1.096, 1.018]            # EXP13 custom die
assert [round(r1[k][0], 3) for k in ("bltraceA", "blcoder")] == [0.985, 1.006]     # EXP15 GDDR7
assert [round(r1[k][1], 3) for k in ("bltraceA", "blcoder")] == [1.008, 1.062]     # EXP15 custom die
allr1 = [v for p in r1.values() for v in p]
assert round(min(allr1), 3) == 0.985 and round(max(allr1), 2) == 1.10              # "0.985–1.10"
pre_g = [q_pre[k][0] for k, _ in TR]
assert round(min(pre_g), 2) == 1.03 and round(max(pre_g), 2) == 1.37               # "1.03–1.37" (GDDR7, as preregistered)
par_g = [q_l4l[k][0] for k, _ in TR if q_ok[k][0]]
par_c = [q_l4l[k][1] for k, _ in TR if q_ok[k][1]]
assert len(par_g) == 4 and round(min(par_g), 3) == 0.920 and round(max(par_g), 3) == 1.010   # EXP20 GDDR7 "0.920–1.010"
assert len(par_c) == 3 and round(min(par_c), 3) == 0.662 and round(max(par_c), 3) == 0.833   # EXP20 custom "0.662–0.833"
assert round(q_l4l["bltraceA"][1], 3) == 0.829 and not q_ok["bltraceA"][1]                 # misses the half-window rule

# R1 replays: the B300 (attention data parallelism) waits for its busiest attention group; the chassis table uses the
# mean context, so only the B300 is charged for uneven groups (review r1 accuracy 5). Not like for like.
# Qwen3-235B is drawn by fig_qwen_replay (family E) since round 1; this figure is DeepSeek-R1 only.
#
# Drawn in real units since 14 Dec 2026 (Kamil's "No ratio axes" rule): each system's own factor (goodput on the trace as
# a % of its own steady-state goodput) as side-by-side bars, the B300 bar drawn; the serving adjustment (chassis factor ÷
# B300 factor) only as the label on each chassis bar.
fac = {"conv": (e13["conv"]["factor_gpu"], e13["conv"]["factor_chassis"], e13["conv"]["custom_v4"]["factor"]),
       "tool": (e13["tool"]["factor_gpu"], e13["tool"]["factor_chassis"], e13["tool"]["custom_v4"]["factor"])}
for k in ("bltraceA", "blcoder"):
    f = e15[k]["factors"]
    fac[k] = (f["gpu"], f["gddr7_exp10_r1"], f["custom_v4_r1"])
for k, _ in TR:                                   # factors reproduce the adjustments read above
    assert abs(fac[k][1] / fac[k][0] - r1[k][0]) < 0.0006 and abs(fac[k][2] / fac[k][0] - r1[k][1]) < 0.0006, k
for k in ("conv", "tool"):
    assert abs(e13[k]["chassis_trace"] / e13[k]["chassis_steady"] - fac[k][1]) < 1e-9
    assert abs(e13[k]["gpu_trace"] / e13[k]["gpu_steady"] - fac[k][0]) < 1e-9

apply()
fig, ax = plt.subplots(figsize=(12, 6.6))
ax.grid(axis="y", color=GRID, lw=1, zorder=0)
W = 0.27
xs_r1 = [0, 1, 2.3, 3.3]
for xi, (k, _) in zip(xs_r1, TR):
    g, c1, c2 = (100 * v for v in fac[k])
    ax.bar(xi - W, g, W * 0.94, color=ORANGE, zorder=3)
    ax.bar(xi, c1, W * 0.94, color=BLUE, zorder=3)
    ax.bar(xi + W, c2, W * 0.94, color=VIOLET, zorder=3)
    ax.text(xi, max(c1, c2) + 2, f"{r1[k][0]:.2f}×", ha="center", va="bottom", fontsize=24, color=BLUE, weight="bold", zorder=5)
    ax.text(xi + W, max(c1, c2) + 13, f"{r1[k][1]:.2f}×", ha="center", va="bottom", fontsize=24, color=VIOLET,
            weight="bold", zorder=5)
import matplotlib.transforms as mtr
ax.set_xticks(xs_r1, ["chat", "tools", "chat", "coding"], fontsize=25)
tr = mtr.blended_transform_factory(ax.transData, ax.transAxes)
for x0, name in ((0, "Mooncake"), (2.3, "Bailian")):     # trace family under each pair of ticks
    ax.text(x0 + 0.5, -0.15, name, transform=tr, ha="center", va="top", fontsize=25, color=INK2)
    ax.plot([x0 - 0.4, x0 + 1.4], [-0.135, -0.135], transform=tr, color=LIGHT, lw=1.5, clip_on=False)
ax.set_xlim(-0.6, 3.9)
ax.set_ylim(0, 131)
ax.set_yticks([0, 25, 50, 75, 100], ["0", "25", "50", "75", "100"])
ax.set_ylabel("Goodput on the trace,\n% of own steady state", fontsize=26, linespacing=1.05)
handles = [plt.Rectangle((0, 0), 1, 1, fc=ORANGE, label="HGX B300"),
           plt.Rectangle((0, 0), 1, 1, fc=BLUE, label="GDDR7 chassis"),
           plt.Rectangle((0, 0), 1, 1, fc=VIOLET, label="custom die (earlier)")]
fig.legend(handles=handles, loc="upper center", ncol=3, fontsize=24, frameon=False, handlelength=1.2,
           columnspacing=1.0, handletextpad=0.4, bbox_to_anchor=(0.5, 1.0))
fig.text(0.5, 0.885, "labels: chassis ÷ B300 · only the B300 is charged for uneven attention groups",
         ha="center", va="center", fontsize=22, color=INK2)
fig.tight_layout(rect=(0, 0.0, 1, 0.86))
save(fig, "fig_serving", tight=False)
print("factors %", {k: [round(100 * v, 1) for v in f] for k, f in fac.items()})
print("R1", {k: [round(v, 3) for v in p] for k, p in r1.items()}, "min", min(allr1), "max", max(allr1))
