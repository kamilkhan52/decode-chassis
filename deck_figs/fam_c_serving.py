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

from style import apply, save, BLUE, VIOLET, INK, INK2, MUTED, GRID, LIGHT, SURFACE, RES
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
apply()
fig, ax = plt.subplots(figsize=(12, 5.8))
ax.axhspan(0.9, 1.1, color="#e9eef7", zorder=0)
ax.axhline(1.0, color=INK2, lw=1.8, zorder=1)
ax.grid(axis="y", color=GRID, lw=1, zorder=0)
DX = 0.17
xs_r1 = [0, 1, 2.3, 3.3]
for xi, (k, _) in zip(xs_r1, TR):
    for j, col in enumerate((BLUE, VIOLET)):
        ax.scatter(xi + (j * 2 - 1) * DX, r1[k][j], s=340, color=col, edgecolors=SURFACE, linewidths=2, zorder=4)
import matplotlib.transforms as mtr
ax.set_xticks(xs_r1, ["chat", "tools", "chat", "coding"], fontsize=25)
tr = mtr.blended_transform_factory(ax.transData, ax.transAxes)
for x0, name in ((0, "Mooncake"), (2.3, "Bailian")):     # trace family under each pair of ticks
    ax.text(x0 + 0.5, -0.17, name, transform=tr, ha="center", va="top", fontsize=25, color=INK2)
    ax.plot([x0 - 0.3, x0 + 1.3], [-0.155, -0.155], transform=tr, color=LIGHT, lw=1.5, clip_on=False)
ax.set_xlim(-0.55, 3.85)
ax.set_ylim(0.84, 1.2)
ax.set_yticks([0.9, 1.0, 1.1, 1.2], ["0.9×", "1.0×", "1.1×", "1.2×"])
ax.set_ylabel("Serving-adjusted ratio,\nchassis ÷ HGX B300", fontsize=27)
# legend in one row above the panel (figure coordinates), not over the data
lx = 0.13
fig.text(lx, 0.95, "●", color=BLUE, fontsize=30, va="center", ha="left")
fig.text(lx + 0.03, 0.95, "GDDR7 chassis", color=BLUE, fontsize=25, va="center", ha="left")
fig.text(lx + 0.33, 0.95, "●", color=VIOLET, fontsize=30, va="center", ha="left")
fig.text(lx + 0.36, 0.95, "custom die (earlier design)", color=VIOLET, fontsize=25, va="center", ha="left")
ax.text(-0.5, 1.185, "B300 charged for uneven attention groups, chassis not", fontsize=24, color=INK2, va="top",
        bbox=dict(fc="#FBFBF8", ec="none", pad=1), zorder=5)
ax.text(-0.5, 0.855, "shaded: “no change” band 0.9–1.1 (preregistered)", fontsize=24, color=INK2, va="bottom",
        bbox=dict(fc="#FBFBF8", ec="none", pad=1), zorder=5)
# label the lowest and highest readings
kv = [(r1[k][j], xi + (j * 2 - 1) * DX, (BLUE, VIOLET)[j]) for xi, (k, _) in zip(xs_r1, TR) for j in (0, 1)]
for (v, x, col), side in ((min(kv), -1), (max(kv), 1)):   # r2 visual R2: min label left of its dot (violet dot sits right)
    ax.text(x + side * 0.12, v, f"{v:.3f}", fontsize=24, color=col, ha="left" if side > 0 else "right", va="center",
            bbox=dict(fc="#FBFBF8", ec="none", pad=1), zorder=5)
fig.tight_layout(rect=(0, 0.0, 1, 0.95))
save(fig, "fig_serving", tight=False)
print("R1", {k: [round(v, 3) for v in p] for k, p in r1.items()}, "min", min(allr1), "max", max(allr1))
