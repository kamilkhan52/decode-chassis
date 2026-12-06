"""fig_serving (slide 19, serving): serving-adjusted ratio on four real request traces, DeepSeek-R1 and Qwen3-235B.

Serving-adjusted ratio = chassis factor ÷ B300 factor, where each side's factor is its goodput on the trace ÷ its own
steady-state goodput (AISim replay, no MTP, median TPOT <= 28.6 ms). It multiplies a steady-state chassis ÷ B300 ratio.
DeepSeek-R1: results/EXP13/part_b.json (Mooncake conv/tool: serving_adjusted_ratio, custom_v4.serving_adjusted_ratio)
and results/EXP15/part_b.json (Bailian Trace A / Coder: adjusted.gddr7_exp10_r1, adjusted.custom_v4_r1).
Qwen3-235B: results/EXP17/part_b.json: adjusted.{gddr7_qwen3,custom_qwen3} (as preregistered; B300 with attention data
parallelism pays imbalance across its 8 attention groups, the chassis replay cannot charge it) and
adjusted_vs_tp8.{...} (post-hoc like-for-like diagnostic: B300 with tensor-parallel attention, no imbalance on either side;
results/EXP17/tp8/). experiments/EXP17_serving_replay_qwen3.md.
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
q_l4l = {k: (e17[k]["adjusted_vs_tp8"]["gddr7_qwen3"], e17[k]["adjusted_vs_tp8"]["custom_qwen3"]) for k, _ in TR}

# Values INVENTORY / the experiment notes quote
assert [round(r1[k][0], 3) for k in ("conv", "tool")] == [1.093, 1.064]            # EXP13 GDDR7
assert [round(r1[k][1], 3) for k in ("conv", "tool")] == [1.096, 1.018]            # EXP13 custom die
assert [round(r1[k][0], 3) for k in ("bltraceA", "blcoder")] == [0.985, 1.006]     # EXP15 GDDR7
assert [round(r1[k][1], 3) for k in ("bltraceA", "blcoder")] == [1.008, 1.062]     # EXP15 custom die
allr1 = [v for p in r1.values() for v in p]
assert round(min(allr1), 3) == 0.985 and round(max(allr1), 2) == 1.10              # "0.985–1.10"
pre_g = [q_pre[k][0] for k, _ in TR]
assert round(min(pre_g), 2) == 1.03 and round(max(pre_g), 2) == 1.37               # "1.03–1.37" (GDDR7, as preregistered)
alll = [v for p in q_l4l.values() for v in p]
assert round(min(alll), 2) == 0.88 and round(max(alll), 2) == 1.06                 # "0.88–1.06" like for like

apply()
fig, ax = plt.subplots(figsize=(17, 6.2))
ax.axhspan(0.9, 1.1, color="#e9eef7", zorder=0)
ax.axhline(1.0, color=INK2, lw=1.8, zorder=1)
ax.grid(axis="y", color=GRID, lw=1)
DX = 0.17
xs_r1 = [0, 1, 2, 3]
xs_q = [4.9, 5.9, 6.9, 7.9]
for xi, (k, _) in zip(xs_r1, TR):
    for j, col in enumerate((BLUE, VIOLET)):
        ax.scatter(xi + (j * 2 - 1) * DX, r1[k][j], s=300, color=col, edgecolors=SURFACE, linewidths=2, zorder=4)
for xi, (k, _) in zip(xs_q, TR):
    for j, col in enumerate((BLUE, VIOLET)):
        xx = xi + (j * 2 - 1) * DX
        a, b = q_pre[k][j], q_l4l[k][j]
        ax.annotate("", xy=(xx, b), xytext=(xx, a),
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=2.2, alpha=0.55, shrinkA=9, shrinkB=10,
                                    mutation_scale=22), zorder=2)
        ax.scatter(xx, a, s=280, facecolors=SURFACE, edgecolors=col, linewidths=3, zorder=4)
        ax.scatter(xx, b, s=300, color=col, edgecolors=SURFACE, linewidths=2, zorder=4)
ax.axvline(3.95, color=MUTED, lw=1.4, ls=(0, (2, 3)), zorder=1)
import matplotlib.transforms as mtr
ax.set_xticks(xs_r1 + xs_q, ["chat", "tools", "chat", "coding"] * 2, fontsize=25)
tr = mtr.blended_transform_factory(ax.transData, ax.transAxes)
for x0 in (0, 2, 4.9, 6.9):     # trace family under each pair of ticks
    ax.text(x0 + 0.5, -0.17, "Mooncake" if x0 in (0, 4.9) else "Bailian", transform=tr, ha="center", va="top",
            fontsize=25, color=INK2)
    ax.plot([x0 - 0.3, x0 + 1.3], [-0.155, -0.155], transform=tr, color=LIGHT, lw=1.5, clip_on=False)
ax.set_xlim(-0.5, 8.4)
ax.set_ylim(0.85, 1.47)
ax.set_yticks([0.9, 1.0, 1.1, 1.2, 1.3, 1.4], ["0.9×", "1.0×", "1.1×", "1.2×", "1.3×", "1.4×"])
ax.set_ylabel("Serving-adjusted ratio,\nchassis ÷ HGX B300", fontsize=27)
# group titles
ax.text(1.5, 1.465, "DeepSeek-R1", fontsize=28, color=INK, ha="center", va="top")
ax.text(6.4, 1.465, "Qwen3-235B", fontsize=28, color=INK, ha="center", va="top")
# direct legend and the Qwen3 reading key, in the empty upper part of the DeepSeek-R1 group
ax.scatter(-0.3, 1.385, s=300, color=BLUE, edgecolors=SURFACE, linewidths=2)
ax.text(-0.18, 1.385, "GDDR7 chassis", fontsize=25, color=BLUE, va="center")
ax.scatter(1.75, 1.385, s=300, color=VIOLET, edgecolors=SURFACE, linewidths=2)
ax.text(1.87, 1.385, "custom die (earlier design)", fontsize=25, color=VIOLET, va="center")
ax.scatter(-0.3, 1.28, s=260, facecolors=SURFACE, edgecolors=INK2, linewidths=3)
ax.text(-0.18, 1.28, "Qwen3 as preregistered: only the B300\npays imbalance across attention groups",
        fontsize=24, color=INK2, va="center", linespacing=1.05)
ax.scatter(-0.3, 1.18, s=280, color=INK2, edgecolors=SURFACE, linewidths=2)
ax.text(-0.18, 1.18, "like for like, neither side pays it (post-hoc)", fontsize=24, color=INK2, va="center")
# label the extremes of the two Qwen3 readings
kmax = max(q_pre, key=lambda k: q_pre[k][0])
xm = xs_q[[k for k, _ in TR].index(kmax)] - DX
ax.text(xm - 0.13, q_pre[kmax][0], f"{q_pre[kmax][0]:.2f}", fontsize=24, color=BLUE, ha="right", va="center")
kmin = min(q_l4l, key=lambda k: q_l4l[k][1])
xn = xs_q[[k for k, _ in TR].index(kmin)] + DX
ax.text(xn + 0.13, q_l4l[kmin][1], f"{q_l4l[kmin][1]:.2f}", fontsize=24, color=VIOLET, ha="left", va="center")
ax.text(-0.38, 0.915, "shaded: “no change” band 0.9–1.1 (preregistered)", fontsize=24, color=INK2, va="center")
fig.tight_layout(rect=(0, 0.035, 1, 1))
save(fig, "fig_serving", tight=False)
print("R1", {k: [round(v, 3) for v in p] for k, p in r1.items()})
print("Q3 pre", {k: [round(v, 3) for v in p] for k, p in q_pre.items()})
print("Q3 l4l", {k: [round(v, 3) for v in p] for k, p in q_l4l.items()})
