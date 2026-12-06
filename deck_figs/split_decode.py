"""EXP21 figures: B300's decode step by component, and B300 + part-of-decode chassis ÷ B300 alone.

python3 -B deck_figs/split_decode.py breakdown|ratio <output.svg|png> [--mobile]
Data: results/EXP21/part1_breakdown.json, results/EXP21/cases/*.json, results/EXP21/reverse_cases/*.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from style import BLUE, GRID, INK2, LIGHT, MUTED, ORANGE, RED, RES, TEAL, VIOLET, AMBER, apply, plt
from matplotlib.ticker import FuncFormatter, MaxNLocator

WL = [("deepseek_v3", 8192, "DeepSeek-R1, 8k"), ("deepseek_v32", 32768, "DeepSeek-V3.2, 32k"),
      ("deepseek_v32", 131072, "DeepSeek-V3.2, 128k"), ("qwen3_235b", 8192, "Qwen3-235B, 8k"),
      ("llama31_70b", 8192, "Llama-3.1-70B, 8k")]
PARTS = [("attn", "Attention over the KV cache", ORANGE), ("expert", "Routed experts", BLUE),
         ("nonexpert", "Other weights", TEAL), ("comm", "Communication", VIOLET),
         ("fixed", "Fixed per-layer time", LIGHT), ("draft", "MTP drafting", AMBER)]


def breakdown(mobile, u=35):
    rows = {(r["model"], r["isl"]): r for r in json.loads((RES / "EXP21/part1_breakdown.json").read_text()) if r["u"] == u}
    fig, ax = plt.subplots(figsize=(5.2, 4.6) if mobile else (12.5, 4.6))
    labels = []
    for i, (mk, isl, lab) in enumerate(WL):
        r = rows[(mk, isl)]
        left = 0.0
        for k, name, c in PARTS:
            v = r["share"].get(k, 0.0) * 100
            ax.barh(i, v, left=left, color=c, height=0.62, label=name if i == 0 else None)
            if v >= 9:
                ax.text(left + v / 2, i, f"{v:.0f}%", ha="center", va="center", color="white" if c != LIGHT else INK2,
                        fontsize=10 if mobile else 14)
            left += v
        labels.append(lab + (" (KV-limited)" if r["kv_limited"] else ""))
    ax.set_yticks(range(len(WL)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel(f"Share of B300's modeled decode step at {u} tok/s per user (%)")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22 if mobile else -0.2), ncol=2 if mobile else 3,
              fontsize=9 if mobile else 13)
    fig.tight_layout()
    return fig


def _load(sub, mk, isl, u, s):
    f = RES / "EXP21" / sub / f"{mk}_{isl // 1024}k_{u}_{s}.json"
    return json.loads(f.read_text()) if f.exists() else None


def ratio(mobile, u=35):
    fig, ax = plt.subplots(figsize=(5.2, 6.0) if mobile else (12.5, 6.0))
    ys, labels = [], []
    for i, (mk, isl, lab) in enumerate(WL):
        for j, (sub, name, c) in enumerate((("cases", "Attention on the chassis", BLUE),
                                            ("reverse_cases", "Experts on the chassis", VIOLET))):
            rs = {s: _load(sub, mk, isl, u, s) for s in ("central", "favourable", "adversarial")}
            if not rs["central"] or rs["central"]["ratio_4yr"] is None:
                continue
            y = i + (j - 0.5) * 0.34
            lo = rs["adversarial"]["ratio_4yr"] or 0.0
            hi = rs["favourable"]["ratio_4yr"]
            ax.plot([lo, hi], [y, y], color=c, linewidth=4, alpha=0.35, solid_capstyle="round")
            ax.plot(rs["central"]["ratio_4yr"], y, "o", color=c, markersize=9 if mobile else 12,
                    label=name if i == 0 else None)
            ax.text(hi + 0.04, y, f"{rs['central']['ratio_4yr']:.2f}×", va="center", fontsize=9 if mobile else 13,
                    color=c)
        ys.append(i)
        labels.append(lab)
    ax.axvline(1.0, color=INK2, linewidth=1.5)
    ax.axvline(1.1, color=RED, linewidth=1.2, linestyle="--")
    ax.set_yticks(ys, labels)
    ax.invert_yaxis()
    ax.grid(axis="x", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.set_major_locator(MaxNLocator(6))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))
    ax.set_xlim(0, None)
    ax.set_xlabel(f"(B300 + chassis) ÷ B300 alone, decode tokens per four-year dollar, {u} tok/s per user")
    ax.text(1.1, -0.75, " 1.10× bar to add a role", color=RED, fontsize=9 if mobile else 12, va="bottom")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17 if mobile else -0.16), ncol=2, fontsize=9 if mobile else 13,
              title="dot: central setting; bar: adversarial to favourable", title_fontsize=9 if mobile else 12)
    fig.tight_layout()
    return fig


def main():
    pa = argparse.ArgumentParser(description=__doc__)
    pa.add_argument("figure", choices=("breakdown", "ratio"))
    pa.add_argument("output", type=Path)
    pa.add_argument("--mobile", action="store_true")
    a = pa.parse_args()
    apply()
    plt.rcParams.update({"font.size": 15, "axes.labelsize": 15, "xtick.labelsize": 14, "ytick.labelsize": 14,
                         "legend.fontsize": 13, "svg.fonttype": "none", "svg.hashsalt": f"exp21-{a.figure}"})
    if a.mobile:
        plt.rcParams.update({"font.size": 11, "axes.labelsize": 10, "xtick.labelsize": 10, "ytick.labelsize": 10})
    fig = {"breakdown": breakdown, "ratio": ratio}[a.figure](a.mobile)
    fig.savefig(a.output, dpi=180, metadata={"Date": None} if a.output.suffix == ".svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    main()
