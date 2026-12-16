"""exp75_cpu_decode: decode on commodity DDR5, measured (experiment 75, Plan 6.1).

Data: results/EXP75/summary.json (written by tools/exp75_analyze.py on Cashew from llama-batched-bench logs, job 869983,
chiu-gpu1, 2x AMD EPYC 9334, llama.cpp b13362, Qwen3-8B / Qwen3-30B-A3B Q8_0, prompt 512, 128 generated tokens).
y = attained bandwidth (weight bytes + KV bytes per step / measured step time) as a share of the DDR5-4800 spec peak
(460.8 GB/s per socket, 921.6 GB/s per node [vendor spec, 12 channels per socket]); mean of the repeats present.
Reference lines: the same machine's streaming read ceiling (best rep, membw) as a share of spec, and the chassis model's
memory efficiency 0.62 (reference setting) and 0.76 (GPU fit, experiment 1).
Run: python3 -B deck_figs/exp75_cpu_decode.py
"""
import json
import statistics
from collections import defaultdict

import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

from style import BLUE, BLUE_L, GRID, INK2, MUTED, RED, RES, apply, save

SPEC = {"socket0": 460.8, "node": 921.6}
d = json.loads((RES / "EXP75" / "summary.json").read_text())
series = defaultdict(lambda: defaultdict(list))
for name, rows in d["runs"].items():
    kind, scope, _ = name.split("_")
    for r in rows:
        series[(kind, scope)][r["b"]].append(r["attained_GBps"] / SPEC[scope])
ceil = {s.replace("membw_", ""): v["read_GBps"] / SPEC[s.replace("membw_", "")] for s, v in d["stream"].items()}

apply()
fig, ax = plt.subplots(figsize=(9.6, 6.4))
STY = {("dense", "socket0"): dict(color=BLUE, marker="o", ls="-", label="Qwen3-8B dense, one socket"),
       ("moe", "socket0"): dict(color=BLUE, marker="D", ls="--", mfc="white", label="Qwen3-30B-A3B MoE, one socket"),
       ("dense", "node"): dict(color=MUTED, marker="o", ls="-", label="dense, both sockets"),
       ("moe", "node"): dict(color=MUTED, marker="D", ls="--", mfc="white", label="MoE, both sockets")}
out = {}
for key, sty in STY.items():
    if key not in series:
        continue
    bs = sorted(series[key])
    ys = [statistics.mean(series[key][b]) for b in bs]
    out["_".join(key)] = dict(zip(bs, [round(y, 3) for y in ys]))
    ax.plot(bs, ys, lw=3.5, ms=13, mew=2.5, **sty)
for scope, y in ceil.items():
    ax.axhline(y, color=INK2, lw=2, ls=":", zorder=1)
    ax.text(33.5, y, f"streaming read,\n{'one socket' if scope == 'socket0' else 'both sockets'} {y:.2f}",
            fontsize=20, color=INK2, va="center", ha="left")
for v, lab in ((0.62, "model, reference 0.62"), (0.76, "model, GPU fit 0.76")):
    ax.axhline(v, color=RED, lw=2, ls="--", zorder=1)
    ax.text(33.5, v, lab, fontsize=20, color=RED, va="center", ha="left")
ax.set_xscale("log", base=2)
ax.xaxis.set_major_locator(FixedLocator([1, 2, 4, 8, 16, 32]))
ax.xaxis.set_minor_locator(NullLocator())
ax.xaxis.set_major_formatter(lambda v, _: f"{v:g}")
ax.set_xlim(0.85, 34)
ax.set_ylim(0, 0.9)
ax.grid(axis="y", color=GRID, lw=1)
ax.set_xlabel("Sequences decoded together (batch)")
ax.set_ylabel("Attained ÷ spec memory\nbandwidth (DDR5-4800)")
ax.legend(loc="upper right", fontsize=19, ncol=1, bbox_to_anchor=(1.0, 1.02))
fig.tight_layout()
fig.subplots_adjust(right=0.72)
print(json.dumps(dict(series=out, ceiling=ceil), indent=1))
save(fig, "exp75_cpu_decode", tight=False)
