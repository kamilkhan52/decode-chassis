"""fig_group_explainer.png: explainer, why few sequences per data-parallel attention group lose on real traffic.

In decode, attention can be spread over data-parallel groups of chips; each group holds some sequences and their KV
cache, and a step ends only when every group has finished, so the step waits for the group holding the most KV.

Left two panels (drawn diagram, real numbers): 4 attention groups, each a stack of its sequences' in-flight contexts
(thousand tokens of KV), once with 4 sequences per group and once with 32. Contexts are drawn from the Mooncake chat
trace exactly as the experiment-32 form-2 excess table was built (tools/exp32_form2.py `excess_table`: a request drawn
with probability proportional to its output length, context = input + U(0, 1) x output; trace path from
tools/exp13_replay.py TRACES["conv"]). The draw shown is the first seed whose busiest-group excess lies within 15 % of
the table's expected value e(4, n) / n (results/EXP32/excess_table.json), i.e. a typical draw, not a picked extreme.

Right: busiest group's extra KV, in % of the average group's KV, against sequences per group, from
results/EXP32/excess_table.json (4,000 Monte Carlo trials per point, sampled from the Mooncake chat and tool traces;
plotted = equal-weight average of the two traces' e(G, n) / n x 100) for 4, 8 and 16 groups [model]. Markers: the
experiment-31 designs at their own groups and sequences per group (results/EXP31/analysis.json rows[*].groups and
layout.seqs_per_group for the evaluator's layouts; results/EXP31/layouts.json rows for the re-laid best layouts) and
HGX B300 (8 attention groups, experiments/EXP31_fidelity_hook_serving.md "B300 8 groups"; sequences per group = its
trace concurrency in results/EXP13/goodput.jsonl ÷ 8). Labels give the AISim factor each layout kept on real
DeepSeek-R1 traffic with the busiest group charged [sim] (EXP31 factor). Floor of 20 sequences per group:
experiments/EXP34_group_term_out_of_sample.md (results/EXP34/analysis.json "floor").
Run: python3 -B deck_figs/group_explainer.py (a few seconds; reads results and the trace read-only).
"""
import json
import math
import random
import sys

import numpy as np

from style import BLUE, GRID, INK, INK2, LIGHT, ORANGE, RED, REPO, RES, SURFACE, VIOLET, apply, plt, save

sys.path.insert(0, str(REPO / "tools"))
from exp13_replay import TRACES  # noqa: E402   (only the trace path table)

EX = json.loads((RES / "EXP32/excess_table.json").read_text())
A31 = json.loads((RES / "EXP31/analysis.json").read_text())["rows"]
L31 = json.loads((RES / "EXP31/layouts.json").read_text())
FLOOR = json.loads((RES / "EXP34/analysis.json").read_text())["floor"]
GP = [json.loads(x) for x in (RES / "EXP13/goodput.jsonl").read_text().splitlines() if x.strip()]
B300_GROUPS = 8          # eight-way attention data parallel: experiments/EXP31_fidelity_hook_serving.md (Question)
NS = sorted({int(k.split(",")[1]) for k in EX["tables"]["conv"]["e"]})


def e_over_n(trace, g, n):
    """e(G, n) / n, linear in n between tabulated points (as tools/exp32_form2.py e_of; G here is always tabulated)."""
    tab = EX["tables"][trace]["e"]
    n_ = min(max(n, NS[0]), NS[-1])
    j = max(k for k in range(len(NS)) if NS[k] <= n_)
    if j == len(NS) - 1:
        e = tab[f"{g},{NS[j]}"]
    else:
        f = (n_ - NS[j]) / (NS[j + 1] - NS[j])
        e = tab[f"{g},{NS[j]}"] * (1 - f) + tab[f"{g},{NS[j + 1]}"] * f
    return e / n


def pct(g, n):
    return 100 * 0.5 * (e_over_n("conv", g, n) + e_over_n("tool", g, n))


# ---- the diagram's draw from the chat trace (same sampling as the excess table) ----
R = [json.loads(x) for x in TRACES["conv"].read_text().splitlines()]
INP = np.array([r["input_length"] for r in R], float)
OUT = np.array([r["output_length"] for r in R], float)
P = OUT / OUT.sum()


def draw(gen, g, n):
    i = gen.choice(len(R), size=(g, n), p=P)
    return (INP[i] + gen.random((g, n)) * OUT[i]) / 1000.0     # thousand tokens


def typical(g, n):
    target = e_over_n("conv", g, n)
    for seed in range(1, 500):
        gen = np.random.default_rng(seed)
        x = draw(gen, g, n)
        s = x.sum(axis=1)
        exc = (s.max() - s.mean()) / s.mean()
        if abs(exc - target) <= 0.15 * target:
            return seed, x
    raise RuntimeError("no typical draw")


apply()
fig = plt.figure(figsize=(17.0, 5.8))
gs = fig.add_gridspec(1, 3, width_ratios=[0.8, 0.8, 1.75], wspace=0.42, left=0.08, right=0.995, top=0.835,
                      bottom=0.37)
G_DRAW = 4
for k, n in enumerate((4, 32)):
    ax = fig.add_subplot(gs[0, k])
    seed, x = typical(G_DRAW, n)
    sums = x.sum(axis=1)
    top, mean = sums.max(), sums.mean()
    for g in range(G_DRAW):
        base = 0.0
        busiest = sums[g] == top
        for v in x[g]:
            ax.bar(g, v, bottom=base, width=0.72, color=(RED if busiest else LIGHT), alpha=(0.85 if busiest else 1.0),
                   edgecolor=SURFACE, linewidth=(1.6 if n <= 8 else 0.6))
            base += v
    ax.axhline(top, color=RED, lw=3, ls="--")
    ax.axhline(mean, color=INK2, lw=2.5, ls=":")
    ax.set_ylim(0, top * 1.34)
    ax.text(-0.5, top * 1.035, f"step waits here: +{100 * (top - mean) / mean:.0f} %", color=RED, fontsize=21,
            va="bottom", ha="left")
    ax.text(int(np.argmin(sums)), mean * 0.97, "mean", color=INK2, fontsize=20, va="top", ha="center")
    ax.set_xticks(range(G_DRAW), [str(g + 1) for g in range(G_DRAW)], fontsize=20)
    ax.set_xlabel("attention group", fontsize=20)
    ax.tick_params(axis="x", length=0)
    ax.tick_params(axis="y", labelsize=20)
    ax.set_xlim(-0.55, G_DRAW - 0.45)
    ax.set_title(f"{n} sequences per group", fontsize=23, color=INK, pad=12)
    ax.set_ylabel("KV held by group\n(thousand tokens)", fontsize=21)
    print(f"diagram n={n}: seed {seed}, busiest {top:.0f}k, mean {mean:.0f}k, excess {100 * (top - mean) / mean:.1f} %")

fig.text(0.5 * (fig.axes[0].get_position().x0 + fig.axes[1].get_position().x1), 0.955,
         "Four attention groups, contexts drawn from the Mooncake chat trace", ha="center", fontsize=21, color=INK2)

# ---- right: mean and busiest group's KV (thousand tokens) in the experiment-31 layouts and HGX B300 ----
ax = fig.add_subplot(gs[0, 2])
names = {"custom_2x2_48x16": ("custom\n2×2 split", VIOLET), "custom_1die_36x20": ("custom\none die", VIOLET),
         "gddr7_leader": ("GDDR7\nchassis", BLUE)}
bars = []                                          # (label, colour, groups, [n chat, n tool], AISim factor)
for key, (label, col) in names.items():
    r = A31[key]
    n = r["layout"]["seqs_per_group"]              # the evaluator's steady-state batch: same on both traces
    bars.append((label, col, r["groups"], [n, n], r["factor"]))
    row = next(x for x in L31[key]["rows"] if x["layout"] == L31[key]["best_layout"])
    if row["grouped"]:                             # tensor-parallel attention has no groups: nothing to plot
        w = int(row["layout"].split("_")[0][1:])
        atp = int(row["layout"].split("_dp")[1])   # layout name: w<width>_ep<ep>_dp<attention tensor width>
        lab = label.split("\n")[1].replace(" split", "") + "\nre-laid"
        bars.append((lab, col, w // atp, [row["seqs_per_group"]] * 2, L31[key]["best_factor"]))
# HGX B300 on the same traces: its trace concurrency (EXP13) over its 8 attention groups
bn = [next(x["concurrency"] for x in GP if x["target"] == "gpu" and x["trace"] == t and not x["mean"]) / B300_GROUPS
      for t in ("conv", "tool")]
bars.append(("HGX\nB300", ORANGE, B300_GROUPS, bn, None))
bars.sort(key=lambda b: sum(b[3]))
MU = {t: EX["tables"][t]["mean_context"] for t in ("conv", "tool")}   # mean in-flight context, tokens
W = 0.38
for i, (label, col, g, ns, f) in enumerate(bars):
    # mean group = n x mean context; busiest = mean + e(G, n) x mean context; equal-weight average of the two traces
    mean_kv = 0.5 * sum(n * MU[t] for n, t in zip(ns, ("conv", "tool"))) / 1000
    exc_kv = 0.5 * sum(e_over_n(t, g, n) * n * MU[t] for n, t in zip(ns, ("conv", "tool"))) / 1000
    busy_kv = mean_kv + exc_kv
    ax.bar(i - W / 2, mean_kv, width=W, color=LIGHT)
    ax.bar(i + W / 2, busy_kv, width=W, color=col)
    ax.text(i + W / 2, busy_kv + 18, f"+{100 * exc_kv / mean_kv:.0f} %", ha="center", va="bottom", fontsize=20,
            color=INK)
    if f is not None:
        ax.text(i, -0.40, f"×{f:.2f}", ha="center", va="top", fontsize=21, color=RED, fontweight="bold",
                transform=ax.get_xaxis_transform())
    nt = sum(ns) / 2
    ax.text(i, -0.04, f"{label}\n{g} × {nt:.0f}", ha="center", va="top", fontsize=19, color=col, linespacing=1.05,
            transform=ax.get_xaxis_transform())
    print(f"{label.replace(chr(10), ' '):20s} {g} groups x {nt:.1f}: mean {mean_kv:.0f}k, busiest {busy_kv:.0f}k "
          f"(+{100 * exc_kv / mean_kv:.0f} %)" + ("" if f is None else f", AISim x{f:.2f}"))
ax.set_xticks([])
ax.set_xlim(-0.6, len(bars) - 0.4)
ax.set_ylim(0, 1250)
ax.set_yticks([0, 250, 500, 750, 1000])
ax.tick_params(labelsize=20)
ax.grid(axis="y", color=GRID)
ax.spines["bottom"].set_color(INK2)
ax.set_ylabel("KV held by group\n(thousand tokens)", fontsize=21)
ax.set_title("grey: mean group · colour: busiest group", fontsize=20, color=INK2, pad=12)
ax.text(0.5, -0.53, "red: score kept on real traffic in the simulator", fontsize=19, color=RED, ha="center",
        va="top", transform=ax.transAxes)
save(fig, "fig_group_explainer", tight=False)
