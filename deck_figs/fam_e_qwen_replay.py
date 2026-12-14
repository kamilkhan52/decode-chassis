"""fig_qwen_replay.png (EXP20): Qwen3-235B paired serving replay, chassis ÷ B300 serving adjustment per trace.
(Since 14 Dec 2026 drawn as per-side goodput bars, % of each system's own steady state; adjustments as labels.)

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


# Drawn in real units since 14 Dec 2026 (Kamil's "No ratio axes" rule): each system's own factor = goodput on the trace
# as a % of its own steady-state goodput (field .factor; the B300's is traces[t].gpu_factor), as side-by-side bars with
# the B300 bar drawn; the serving adjustment (chassis factor ÷ B300 factor) only as the label on each chassis bar.
from style import ORANGE
fig, axes = plt.subplots(1, 2, figsize=(17, 6.9), sharey=True)
H = 0.27
OFF = {"slowest": -H, "gpu": 0.0, "balanced": H}        # busiest-group arm on top, B300 in the middle, even work below
for ax, (design, (title, color)) in zip(axes, DESIGNS.items()):
    q_slow = []
    for y, (key, name) in enumerate(TRACES.items()):
        t = res["traces"][key]
        bal, slow = t[design]["balanced"], t[design]["slowest"]
        qb, qs = qualifies(t, bal), qualifies(t, slow)
        close(slow["adjustment"], EXPECT[design][y], 0.0015, f"{design} {key} slowest adjustment")
        for arm in (bal, slow):                       # factor = trace ÷ steady goodput; adjustment = factor ÷ B300's
            close(arm["factor"], arm["trace"]["output_tok_s"] / arm["mean"]["output_tok_s"], 1e-9, f"{design} {key} factor")
            close(arm["adjustment"], arm["factor"] / t["gpu_factor"], 1e-9, f"{design} {key} adjustment")
        if qs:
            q_slow.append(slow["adjustment"])
        g = 100 * t["gpu_factor"]
        ax.barh(y + OFF["gpu"], g, H * 0.92, color=ORANGE, alpha=1.0 if t["gpu_qualified"] else 0.4, zorder=3)
        ax.barh(y + OFF["slowest"], 100 * slow["factor"], H * 0.92, color=color, alpha=1.0 if qs else 0.4, zorder=3)
        ax.barh(y + OFF["balanced"], 100 * bal["factor"], H * 0.92, color=SURFACE, edgecolor=color, lw=2.6,
                alpha=1.0 if qb else 0.4, zorder=3)
        ax.text(100 * slow["factor"] + 1.5, y + OFF["slowest"], f"{slow['adjustment']:.2f}×", ha="left", va="center",
                fontsize=25, color=INK if qs else MUTED, weight="bold" if qs else "normal", zorder=5)
        ax.text(100 * bal["factor"] + 1.5, y + OFF["balanced"], f"{bal['adjustment']:.2f}×", ha="left", va="center",
                fontsize=23, color=INK2 if qb else MUTED, zorder=5)
    lo, hi = min(q_slow), max(q_slow)
    if design == "gddr7_qwen3":
        close(lo, 0.920, 0.0015, "GDDR7 qualified low"); close(hi, 1.010, 0.0015, "GDDR7 qualified high")
    else:
        close(lo, 0.662, 0.0015, "custom qualified low"); close(hi, 0.833, 0.0015, "custom qualified high")
    ax.set_title(f"{title}: {lo:.2f}–{hi:.2f}×", color=color, fontsize=28, pad=12)
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=10, labelsize=26, labelcolor=INK)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlim(0, 128)
axes[0].set_yticks(range(len(TRACES)), [n.replace(", long run", ",\nlong run") for n in TRACES.values()],
                   linespacing=1.0)
axes[0].set_ylim(len(TRACES) - 0.5, -0.5)
fig.supxlabel("Goodput on the trace, % of the system's own steady state (35 tok/s per user)",
              fontsize=25, x=0.587, y=0.015)
handles = [plt.Rectangle((0, 0), 1, 1, fc=INK2, label="chassis, busiest group charged"),
           plt.Rectangle((0, 0), 1, 1, fc=ORANGE, label="HGX B300"),
           plt.Rectangle((0, 0), 1, 1, fc=SURFACE, ec=INK2, lw=2.4, label="chassis, even work assumed")]
fig.legend(handles=handles, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0), fontsize=24,
           handletextpad=0.4, columnspacing=1.2, frameon=False)
fig.text(0.5, 0.875, "labels: chassis ÷ B300 · faint: misses the half-window rule", ha="center", va="center",
         fontsize=23, color=INK2)
fig.subplots_adjust(left=0.19, right=0.985, bottom=0.17, top=0.75, wspace=0.07)
save(fig, "fig_qwen_replay", tight=False)
