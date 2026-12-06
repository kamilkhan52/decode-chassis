"""EXP22 figure: experts-on-chassis split under each single stress, per workload.

python3 -B deck_figs/split_harden.py <output.svg|png> [--mobile]
Data: results/EXP22/cases/*_35_*.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from style import AMBER, BLUE, GRID, INK2, ORANGE, RED, RES, TEAL, VIOLET, apply, plt
from matplotlib.ticker import FuncFormatter, MaxNLocator

WL = [("deepseek_v3", 8192, "DeepSeek-R1, 8k", BLUE), ("deepseek_v32", 32768, "DeepSeek-V3.2, 32k", TEAL),
      ("deepseek_v32", 131072, "DeepSeek-V3.2, 128k", AMBER), ("qwen3_235b", 8192, "Qwen3-235B, 8k", VIOLET)]
ROWS = [("central21", "EXP21 central (before corrections)"),
        ("central22", "Central, corrected (draft experts in HBM, skew after rebalancing)"),
        ("s1_no_pingpong", "No two-batch overlap"),
        ("s2_layer_53us", "53 µs fixed time per layer on the chassis"),
        ("s3_cross_20us", "20 µs per network crossing"),
        ("s4_link_high", "High price per 800G link"),
        ("s5_gemm_half", "Half the matrix-multiply efficiency on the chassis"),
        ("s6_b300_frontier", "B300 attention raised to its measured frontier"),
        ("s7_net_eq", "Network as inefficient as B300's own collectives"),
        ("s8_skew_static", "Routing skew without expert rebalancing"),
        ("s9_prices", "Chassis at high prices, B300 at its low price"),
        ("adv22", "All stresses together")]


def _load(mk, isl, u, s):
    f = RES / "EXP22" / "cases" / f"{mk}_{isl // 1024}k_{u}_{s}.json"
    return json.loads(f.read_text()) if f.exists() else None


def figure(mobile, u=35):
    fig, ax = plt.subplots(figsize=(5.6, 8.2) if mobile else (12.5, 7.4))
    for j, (mk, isl, lab, c) in enumerate(WL):
        for i, (s, _) in enumerate(ROWS):
            r = _load(mk, isl, u, s)
            if not r or r["ratio_4yr"] is None:
                continue
            y = i + (j - 1.5) * 0.17
            ax.plot(r["ratio_4yr"], y, "o", color=c, markersize=6 if mobile else 9, label=lab if i == 1 else None,
                    markerfacecolor="white" if s == "central21" else c, markeredgewidth=1.6)
    ax.axvline(1.0, color=INK2, linewidth=1.5)
    ax.axvline(1.1, color=RED, linewidth=1.2, linestyle="--")
    for y in (1.5, len(ROWS) - 1.5):
        ax.axhline(y, color=GRID, linewidth=1.0)
    ax.set_yticks(range(len(ROWS)), [t for _, t in ROWS])
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_locator(MaxNLocator(6))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))
    lo = min(0.5, ax.get_xlim()[0])
    ax.set_xlim(lo, max(1.6, ax.get_xlim()[1]))
    ax.set_xlabel(f"(B300 + experts chassis) ÷ B300 alone,\ndecode tokens per four-year dollar, {u} tok/s per user")
    ax.text(1.1, -0.7, " 1.10× bar", color=RED, fontsize=9 if mobile else 12, va="bottom")
    ax.legend(loc="upper center", bbox_to_anchor=(0.3 if mobile else 0.35, -0.12 if mobile else -0.13),
              ncol=2 if mobile else 4, fontsize=9 if mobile else 12)
    fig.tight_layout()
    return fig


def main():
    pa = argparse.ArgumentParser(description=__doc__)
    pa.add_argument("output", type=Path)
    pa.add_argument("--mobile", action="store_true")
    a = pa.parse_args()
    apply()
    plt.rcParams.update({"font.size": 14, "axes.labelsize": 14, "xtick.labelsize": 13, "ytick.labelsize": 13,
                         "legend.fontsize": 12, "svg.fonttype": "none", "svg.hashsalt": "exp22"})
    if a.mobile:
        plt.rcParams.update({"font.size": 10, "axes.labelsize": 10, "xtick.labelsize": 9, "ytick.labelsize": 9})
    fig = figure(a.mobile)
    fig.savefig(a.output, dpi=180, metadata={"Date": None} if a.output.suffix == ".svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    main()
