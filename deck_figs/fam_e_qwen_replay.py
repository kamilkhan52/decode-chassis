"""fig_qwen_replay.png (EXP20): Qwen3-235B paired serving replay, chassis ÷ B300 serving adjustment per trace.

Both the chassis and the B300 wait for their busiest attention group. Filled dot = busiest group charged (the
qualified serving adjustment); hollow dot = even work assumed. Faint dots miss the half-window rule
(trace not qualified on either side), dotted connectors mark pairs where one or both arms miss it, exactly as the
research lane's deck_figs/qwen_group_replay.py `adjustment` figure does.
Data: results/EXP20/analysis.json (Mooncake chat 'conv', Mooncake tools 'tool') updated with
results/EXP20/bailian_extended/analysis.json (longer 8,000-request Bailian windows 'bltraceA', 'blcoder');
fields traces[t][design][balanced|slowest].adjustment, .trace.qualified, .mean.qualified, traces[t].gpu_qualified.
"""
from fam_e_common import close, load
from style import BLUE, GRID, INK, INK2, MUTED, SURFACE, VIOLET, apply, plt, save
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

apply()
res = load("EXP20/analysis.json")
res["traces"].update(load("EXP20/bailian_extended/analysis.json")["traces"])
TRACES = {"conv": "Mooncake chat", "tool": "Mooncake tools",
          "bltraceA": "Bailian chat, long run", "blcoder": "Bailian coding, long run"}
DESIGNS = {"gddr7_qwen3": ("GDDR7 chassis", BLUE), "custom_qwen3": ("Custom memory", VIOLET)}
EXPECT = {"gddr7_qwen3": (0.920, 0.995, 1.004, 1.010), "custom_qwen3": (0.662, 0.735, 0.829, 0.833)}


def qualifies(trace, arm):
    return trace["gpu_qualified"] and arm["trace"]["qualified"] and arm["mean"]["qualified"]


fig, axes = plt.subplots(1, 2, figsize=(17, 6.0), sharey=True)
for ax, (design, (title, color)) in zip(axes, DESIGNS.items()):
    q_slow = []
    for y, (key, name) in enumerate(TRACES.items()):
        t = res["traces"][key]
        bal, slow = t[design]["balanced"], t[design]["slowest"]
        qb, qs = qualifies(t, bal), qualifies(t, slow)
        close(slow["adjustment"], EXPECT[design][y], 0.0015, f"{design} {key} slowest adjustment")
        if qs:
            q_slow.append(slow["adjustment"])
        ax.plot([bal["adjustment"], slow["adjustment"]], [y, y], color=color, alpha=0.55, linewidth=3.5,
                linestyle="-" if (qb and qs) else ":", zorder=2)
        ax.plot(bal["adjustment"], y, "o", markersize=20, markerfacecolor=SURFACE, markeredgecolor=color,
                markeredgewidth=3, alpha=1.0 if qb else 0.4, zorder=3)
        ax.plot(slow["adjustment"], y, "o", markersize=22, markerfacecolor=color, markeredgecolor="white",
                markeredgewidth=2, alpha=1.0 if qs else 0.4, zorder=4)
        ax.text(slow["adjustment"] - 0.035, y, f"{slow['adjustment']:.2f}×", ha="right", va="center",
                fontsize=26, color=INK if qs else MUTED)
    lo, hi = min(q_slow), max(q_slow)
    if design == "gddr7_qwen3":
        close(lo, 0.920, 0.0015, "GDDR7 qualified low"); close(hi, 1.010, 0.0015, "GDDR7 qualified high")
    else:
        close(lo, 0.662, 0.0015, "custom qualified low"); close(hi, 0.833, 0.0015, "custom qualified high")
    ax.set_title(f"{title}: {lo:.2f}–{hi:.2f}×", color=color, fontsize=28, pad=12)
    ax.axvline(1.0, color=INK2, linewidth=2.6, zorder=1)
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=10, labelsize=27, labelcolor=INK)
    ax.set_xticks([0.75, 1.0, 1.25])
    ax.set_xlim(0.55, 1.43)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))
axes[0].set_yticks(range(len(TRACES)), list(TRACES.values()))
axes[0].set_ylim(len(TRACES) - 0.5, -0.5)
fig.supxlabel("Serving adjustment, chassis ÷ B300, at 35 tok/s per user",
              fontsize=25, x=0.6, y=0.015)
handles = [Line2D([], [], marker="o", linestyle="", markersize=20, markerfacecolor=INK2, markeredgecolor="white",
                  label="busiest group charged"),
           Line2D([], [], marker="o", linestyle="", markersize=18, markerfacecolor=SURFACE, markeredgecolor=INK2,
                  markeredgewidth=3, label="even work assumed"),
           Line2D([], [], marker="o", linestyle="", markersize=20, markerfacecolor=INK2, markeredgecolor="white",
                  alpha=0.4, label="faint: misses half-window rule")]
fig.legend(handles=handles, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0), fontsize=25,
           handletextpad=0.2, columnspacing=1.0)
fig.subplots_adjust(left=0.245, right=0.985, bottom=0.2, top=0.78, wspace=0.07)
save(fig, "fig_qwen_replay", tight=False)
