"""EXP42 figure: where the GDDR7 chassis loses tokens per TB/s against HGX B300 on DeepSeek-R1 at 35 tokens/s per user.
Waterfall in real units (tokens/s per TB/s of memory bandwidth): the chassis, then each term swapped to B300's value
(Shapley factor, so the order does not matter), ending at B300's modelled and then measured rate.

Reads results/EXP42/analysis.json (tools/exp42_decompose.py [model]; B300 reference [measured InferenceX]).
Run: python3 -B deck_figs/exp42_gap.py
"""
import json

import numpy as np

from style import BLUE, BLUE_L, INK2, LIGHT, ORANGE, ORANGE_L, RES, apply, plt, save

A = json.loads((RES / "EXP42" / "analysis.json").read_text())
STEPS = [("D", "busiest-group\ncharge off"), ("C", "memory\nefficiency"), ("B", "fabric\nbandwidth"),
         ("A", "compute\nper byte"), ("E", "8 large chips\nnot 32 small")]


def fig_gap(key="deepseek_v3_35", name="exp42_gap"):
    apply()
    c = A["cases"][key]
    f = c["factor"]
    fig, ax = plt.subplots(figsize=(19, 7.6))
    labels, bottoms, heights, colors = ["GDDR7\nchassis"], [0], [c["chassis_tok_per_tbs"]], [BLUE]
    cur = c["chassis_tok_per_tbs"]
    for t, lab in STEPS:
        nxt = cur * f[t]
        labels.append(lab)
        bottoms.append(cur)
        heights.append(nxt - cur)
        colors.append(BLUE_L)
        cur = nxt
    cur *= f["residual"]
    labels += ["B300\nour model", "B300\nmeasured"]
    bottoms += [0, c["b300_model_tok_per_tbs"]]
    heights += [c["b300_model_tok_per_tbs"], c["b300_reference_tok_per_tbs"] - c["b300_model_tok_per_tbs"]]
    colors += [ORANGE_L, ORANGE]
    x = np.arange(len(labels))
    ax.bar(x, heights, 0.66, bottom=bottoms, color=colors, edgecolor=[BLUE] + [BLUE] * 5 + [ORANGE, ORANGE], linewidth=2)
    tops = [b + h for b, h in zip(bottoms, heights)]
    for i, (tp, h) in enumerate(zip(tops, heights)):
        if i == 0:
            txt = f"{tp:.0f}"
        elif i <= len(STEPS):
            txt = f"×{f[STEPS[i - 1][0]]:.2f}"
        elif i == len(STEPS) + 1:
            txt = f"{tp:.0f}"
        else:
            txt = f"×{f['F']:.2f}\n= {tp:.0f}"
        ax.text(i, tp + 10, txt, ha="center", va="bottom", fontsize=25, color=INK2)
    for i in range(len(labels) - 1):   # connectors
        ax.plot([i + 0.33, i + 0.67], [tops[i]] * 2 if i < len(STEPS) else [tops[i]] * 2, color=LIGHT, lw=2)
    ax.set_xticks(x, labels, fontsize=21)
    ax.set_ylabel("tokens/s per TB/s\nof memory bandwidth", fontsize=25)
    ax.set_ylim(0, c["b300_reference_tok_per_tbs"] * 1.22)
    save(fig, name)


if __name__ == "__main__":
    fig_gap()
