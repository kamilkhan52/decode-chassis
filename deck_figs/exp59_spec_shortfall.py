"""EXP59 figure (12 Dec): where measured speculative decoding falls short of our draft model at large batch, and what it does
to the Qwen3 comparison. Left: time per output token of speculative (MTP) runs at batch per GPU >= 20 (8k in / 1k out,
disaggregated, Blackwell parts), measured = 1, against our model after its error on the matching plain runs is divided out
(= 1 / shortfall; median and range over groups and bins; results/EXP59/spec_gain.json "bins"). Right: Qwen3-235B, HBM4 per chip,
tokens per four-year $ with the HGX B300 = 1 (results/EXP59/applied_bound.json). Run: python3 -B deck_figs/exp59_spec_shortfall.py
"""
import json
import statistics as st

from style import HBM, HBM_L, INK, INK2, LIGHT, MUTED, ORANGE, RES, apply, plt, save

CASES = [("dynamo-trt", "deepseek_v3", "DeepSeek\nTensorRT-LLM"), ("dynamo-sglang", "deepseek_v3", "DeepSeek\nSGLang"),
         ("dynamo-trt", "qwen35_397b", "Qwen3.5\nTensorRT-LLM"), ("dynamo-sglang", "qwen35_397b", "Qwen3.5\nSGLang")]


def main(name="exp59_spec_shortfall"):
    apply()
    d = json.loads((RES / "EXP59" / "spec_gain.json").read_text())
    ab = json.loads((RES / "EXP59" / "applied_bound.json").read_text())
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(16.0, 5.6), gridspec_kw=dict(width_ratios=[1.45, 1]))
    for i, (fw, mk, lab) in enumerate(CASES):
        v = []
        for key, bins in d["bins"].items():
            hw, f, m, _, isl = key.split("|")
            if f == fw and m == mk and isl == "8192" and hw in ("b200", "b300", "gb200", "gb300"):
                v += [1 / b["shortfall"] for bn, b in bins.items() if bn in ("20-80", "80-1e+09")]
        y = st.median(v)
        ax.bar(i - 0.2, 1.0, 0.38, color=MUTED, label="measured" if i == 0 else None)
        ax.bar(i + 0.2, y, 0.38, color=LIGHT, edgecolor=INK2, linewidth=2, label="our model" if i == 0 else None)
        ax.plot([i + 0.2, i + 0.2], [min(v), max(v)], color=INK, lw=3)
        ax.text(i + 0.2, max(max(v), y) + 0.03, f"{y:.2f}", ha="center", va="bottom", fontsize=22, color=INK)
    ax.set_xticks(range(len(CASES)), [c[2] for c in CASES], fontsize=20)
    ax.set_ylabel("time per token with speculation,\nlarge batch (measured = 1)", fontsize=21)
    ax.set_ylim(0, 1.5)
    ax.tick_params(axis="y", labelsize=20)
    ax.legend(loc="upper right", fontsize=20, ncol=2, frameon=False)
    h = ab["families"]["hbm4"]
    rows = [("as\nmodelled", "primary", HBM_L), ("chassis\nshares it", "chassis_shares", "white"),
            ("B300 gains\nin full", "r1_bound", "white")]
    for i, (lab, k, col) in enumerate(rows):
        for j, (w, wl) in enumerate((("bltraceA", "chat"), ("blcoder", "coding"))):
            y = h[w][k]
            x = i + (j - 0.5) * 0.4
            bx.bar(x, y, 0.36, color=col, edgecolor=HBM, linewidth=2.5, hatch="//" if j else None,
                   label=wl if i == 0 else None)
            bx.text(x, y + 0.03, f"{y:.2f}", ha="center", va="bottom", fontsize=19, color=INK, rotation=90)
    bx.bar(3, 1.0, 0.5, color=ORANGE)
    bx.text(3, 1.02, "1.00", ha="center", va="bottom", fontsize=20, color=INK)
    bx.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    bx.set_xticks(range(4), [r[0] for r in rows] + ["HGX\nB300"], fontsize=18)
    bx.set_ylabel("Qwen3 tokens per four-year $\n(B300 = 1), HBM4 per chip", fontsize=21)
    bx.set_ylim(0, 1.5)
    bx.tick_params(axis="y", labelsize=20)
    bx.legend(loc="upper right", fontsize=20, ncol=2, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
