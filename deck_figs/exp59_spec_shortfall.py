"""EXP59 figure (12 Dec): why measured speculative decoding falls short of our draft model at large batch on Qwen3.5.
Left: time per output token of speculative (MTP) runs at batch per GPU >= 20 (8k in / 1k out, disaggregated), measured = 1,
against our model after its error on the matching plain runs is divided out (= 1 / shortfall), with the recurrent state charged
once per step (as before) and once per verified token (Params.state_per_token); DeepSeek on TensorRT-LLM (no state) for
reference (results/EXP59/spec_gain.json, state_per_token.json). Right: Qwen3-235B, HBM4 per chip, tokens per four-year $ with
the HGX B300 = 1, B300 raised by the Qwen3.5 factor or by DeepSeek-R1's (results/EXP59/applied_bound.json, from EXP57).
Run: python3 -B deck_figs/exp59_spec_shortfall.py
"""
import json
import statistics as st

from style import HBM, HBM_L, INK, INK2, LIGHT, MUTED, ORANGE, RES, apply, plt, save

# r32: shown 1,411 px wide from a 16 in figure = 1.225 px per pt; 24 px needs 19.6 pt, so every text element is >= 21 pt.
FS = 21

def main(name="exp59_spec_shortfall"):
    apply()
    d = json.loads((RES / "EXP59" / "spec_gain.json").read_text())
    sp = json.loads((RES / "EXP59" / "state_per_token.json").read_text())["large_batch"]
    ab = json.loads((RES / "EXP59" / "applied_bound.json").read_text())
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(16.0, 5.6), gridspec_kw=dict(width_ratios=[1.45, 1]))
    # DeepSeek on TensorRT-LLM (no recurrent state): median over groups and the two large-batch bins.
    v = []
    for key, bins in d["bins"].items():
        hw, f, m, _, isl = key.split("|")
        if f == "dynamo-trt" and m == "deepseek_v3" and isl == "8192" and hw in ("b200", "b300", "gb200", "gb300"):
            v += [1 / b["shortfall"] for bn, b in bins.items() if bn in ("20-80", "80-1e+09")]
    cases = [("DeepSeek\nTensorRT-\nLLM", st.median(v), None)]
    for key, lab in (("gb300|dynamo-sglang|fp8", "Qwen3.5\nSGLang\nGB300"), ("gb200|dynamo-sglang|fp8", "Qwen3.5\nSGLang\nGB200"),
                     ("gb300|dynamo-trt|fp4", "Qwen3.5\nTensorRT-\nLLM")):
        cases.append((lab, 1 / sp[key]["a0.708|once"]["shortfall"], 1 / sp[key]["a0.708|per_token"]["shortfall"]))
    for i, (lab, once, per) in enumerate(cases):
        ax.bar(i - 0.27, 1.0, 0.26, color=MUTED, label="measured" if i == 0 else None)
        ax.bar(i, once, 0.26, color=LIGHT, edgecolor=INK2, linewidth=2, label="model: state once per step" if i == 1 else None)
        ax.text(i, once + 0.03, f"{once:.2f}", ha="center", va="bottom", fontsize=FS, color=INK, rotation=90)
        if per is not None:
            ax.bar(i + 0.27, per, 0.26, color=HBM_L, edgecolor=HBM, linewidth=2, label="state per verified token" if i == 1 else None)
            ax.text(i + 0.27, per + 0.03, f"{per:.2f}", ha="center", va="bottom", fontsize=FS, color=INK, rotation=90)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(range(len(cases)), [c[0] for c in cases], fontsize=FS)
    ax.set_ylabel("time per token with speculation,\nlarge batch (measured = 1)", fontsize=FS)
    ax.set_ylim(0, 2.5)   # r32: room for the 21 pt rotated labels under the legend
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.tick_params(axis="y", labelsize=FS)
    hh, ll = ax.get_legend_handles_labels()
    ax.legend(hh, ll, loc="upper left", fontsize=FS, ncol=1, frameon=False)
    h = ab["families"]["hbm4"]
    # EXP60 ruling (12 Dec): neither end preferred; 1.33 kept as "a lower uplift, as Llama-70B suggests", 1.55 = R1's measured.
    rows = [("B300 × 1.33\n(lower uplift)", "primary", HBM_L), ("B300 × 1.55\n(R1's uplift)", "r1_bound", HBM_L)]
    for i, (lab, k, col) in enumerate(rows):
        for j, (w, wl) in enumerate((("bltraceA", "chat"), ("blcoder", "coding"))):
            y = h[w][k]
            x = i * 1.2 + (j - 0.5) * 0.4   # r32: groups 1.2 apart so the 21 pt tick labels clear
            bx.bar(x, y, 0.36, color=col, edgecolor=HBM, linewidth=2.5, hatch="//" if j else None,
                   label=wl if i == 0 else None)
            bx.text(x, y + 0.03, f"{y:.2f}", ha="center", va="bottom", fontsize=FS, color=INK, rotation=90)
    bx.bar(2.3, 1.0, 0.5, color=ORANGE)
    bx.text(2.3, 1.02, "1.00", ha="center", va="bottom", fontsize=FS, color=INK)
    bx.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    bx.set_xticks([0, 1.2, 2.3], [r[0] for r in rows] + ["HGX\nB300"], fontsize=FS)
    bx.set_ylabel("Qwen3 tokens per four-year $\n(B300 = 1), HBM4 per chip", fontsize=FS)
    bx.set_ylim(0, 1.7)
    bx.set_yticks([0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5])
    bx.tick_params(axis="y", labelsize=FS)
    bx.legend(loc="upper right", fontsize=FS, ncol=1, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
