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
ROWS = [("central21", "Earlier central model"),
        ("central22", "Corrected central model"),
        ("s1_no_pingpong", "No two-batch overlap"),
        ("s2_layer_53us", "53 µs fixed time per layer on the chassis"),
        ("s3_cross_20us", "20 µs per network crossing"),
        ("s4_link_high", "High price per 800G link"),
        ("s5_gemm_half", "Half the matrix-multiply efficiency on the chassis"),
        ("s6_b300_frontier", "B300 attention raised to its measured frontier"),
        ("s7_net_eq", "Network at B300's fitted efficiency"),
        ("s8_skew_drift", "Routing shifts between balancing updates"),
        ("s9_prices", "High chassis inputs and low B300 price"),
        ("adv22", "Combined timing and routing stress")]


def focus_figure(mobile):
    """Contrast the central and serial cases, then apply the stronger baseline to the central case."""
    audit = json.loads((RES / "EXP22" / "audit.json").read_text())
    fig, ax = plt.subplots(figsize=(5.0, 4.35) if mobile else (11.8, 5.1))
    fig.subplots_adjust(left=.29 if mobile else .23, right=.96, bottom=.38 if mobile else .28, top=.90)
    tracks = (("central22", "best_ratio_4yr", "Full overlap", BLUE, "o"),
              ("s1_no_pingpong", "best_ratio_4yr", "Serial batches", ORANGE, "s"),
              ("central22", "best_ratio_stronger_b300", "Full overlap, stronger B300", VIOLET, "D"))
    for i, w in enumerate(audit["workloads"]):
        rows = w["settings"]
        ax.axhline(i, color=GRID, linewidth=1)
        for j, (setting, field, label, color, marker) in enumerate(tracks):
            ax.plot(rows[setting][field], i + (j - 1) * .19, marker=marker, linestyle="none",
                    color=color, markersize=7 if mobile else 11, label=label if i == 0 else None)
    names = ["R1, 8k", "V3.2, 32k", "V3.2, 128k", "Qwen3, 8k"] if mobile else [row[2] for row in WL]
    ax.set_yticks(range(len(names)), names)
    ax.set_xlim(.65, 1.53)
    ax.set_ylim(3.55, -.55)
    ax.axvline(1, color=INK2, linewidth=1.6)
    ax.text(1, 1.015, "Parity", transform=ax.get_xaxis_transform(), ha="center", va="bottom", color=INK2)
    ax.set_xticks([.7, .8, .9, 1, 1.1, 1.2, 1.3, 1.4, 1.5] if not mobile else [.7, .9, 1.1, 1.3, 1.5])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}×"))
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=8)
    ax.set_xlabel("Tokens per four-year dollar\n(B300 + chassis) ÷ B300 alone" if mobile else
                  "Tokens per four-year dollar (B300 + chassis) ÷ B300 alone")
    fig.legend(loc="lower center", bbox_to_anchor=(.53, .015),
               ncol=1 if mobile else 3, fontsize=10 if mobile else 14)
    return fig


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
    pa.add_argument("--focus", action="store_true", help="Show the central, serial and stronger-baseline results")
    a = pa.parse_args()
    apply()
    plt.rcParams.update({"font.size": 14, "axes.labelsize": 14, "xtick.labelsize": 13, "ytick.labelsize": 13,
                         "legend.fontsize": 12, "svg.fonttype": "none", "svg.hashsalt": "exp22"})
    if a.mobile:
        plt.rcParams.update({"font.size": 10, "axes.labelsize": 10, "xtick.labelsize": 9, "ytick.labelsize": 9})
    if a.focus:
        plt.rcParams.update({"font.size": 11 if a.mobile else 18, "axes.labelsize": 11 if a.mobile else 16,
                             "xtick.labelsize": 10 if a.mobile else 15, "ytick.labelsize": 11 if a.mobile else 17})
    fig = focus_figure(a.mobile) if a.focus else figure(a.mobile)
    fig.savefig(a.output, dpi=180, metadata={"Date": None} if a.output.suffix == ".svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    main()
