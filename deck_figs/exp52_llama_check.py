"""EXP52 figure (12 Dec): is the B300 we compare against calibrated on Llama-70B? Two panels.
Left: time per output token on an 8-GPU B200 server running Llama-3.3-70B FP8 with TensorRT-LLM, 1k in / 1k out, 4 requests,
by tensor-parallel width: InferenceX measured [measured, public benchmark] against our step model with overheads fitted on
DeepSeek-R1 and with overheads refitted on the Llama runs [model] (results/EXP52/points.json).
Right: Llama-3.1-70B FP8 decode tokens/s per GPU at 35 tok/s per user, coding-window lengths (5,836 in / 796 out):
the Llama-calibrated model alone (the central reference after the review), the old reference (R1-fitted model × R1's
measured ÷ model factor), and the GPU-favourable bound (Llama-calibrated model × R1's factor) (results/EXP52/refs.json). Run: python3 -B deck_figs/exp52_llama_check.py
"""
import json

from style import INK, INK2, ORANGE, ORANGE_L, LIGHT, RES, apply, plt, save


def main(name="exp52_llama_check"):
    apply()
    pts = [r for r in json.loads((RES / "EXP52" / "points.json").read_text())
           if (r["hw"], r["framework"], r["isl"], r["osl"], r["conc"]) == ("b200", "trt", 1024, 1024, 4)]
    pts.sort(key=lambda r: r["tp"])
    rf = json.loads((RES / "EXP52" / "refs.json").read_text())["35|5836|796"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(16.0, 5.6), gridspec_kw=dict(width_ratios=[1.45, 1.0]))
    w = 0.27
    series = [("tpot_ms_measured", "measured (InferenceX)", ORANGE, None),
              ("tpot_ms_current", "model, R1-fitted overheads", "white", "//"),
              ("tpot_ms_refit_trt", "model, refitted on Llama", ORANGE_L, None)]
    for i, r in enumerate(pts):
        for j, (k, _, col, hatch) in enumerate(series):
            x = i + (j - 1) * w
            a.bar(x, r[k], w * 0.92, color=col, edgecolor=ORANGE, linewidth=2, hatch=hatch)
            a.text(x, r[k] + 0.25, f"{r[k]:.1f}", ha="center", va="bottom", fontsize=19, color=INK)
    a.set_xticks(range(len(pts)), [f"{r['tp']} GPU{'s' if r['tp'] > 1 else ''}" for r in pts], fontsize=22)
    a.set_ylabel("ms per output token", fontsize=24)
    a.set_ylim(0, 26)   # r28: room for the legend above the 20 pt labels
    a.set_title("B200, Llama-70B FP8, TensorRT-LLM, 4 requests", fontsize=22, color=INK2, loc="left")
    from matplotlib.patches import Patch
    a.legend(handles=[Patch(facecolor=c, edgecolor=ORANGE, hatch=h, linewidth=2, label=l) for _, l, c, h in series],
             loc="upper right", fontsize=20, frameon=False)
    labs = ["Llama-fitted\nmodel (used)", "old: R1-fitted\n× R1 uplift", "bound: Llama-\nfitted × R1 uplift"]
    vals = [rf["C_trt"] / 8, rf["A"] / 8, rf["reference"] / 8]
    for i, (val, col, hatch) in enumerate(zip(vals, [ORANGE, "white", ORANGE_L], [None, "//", "xx"])):
        b.bar(i, val, 0.62, color=col, edgecolor=ORANGE, linewidth=2, hatch=hatch)
        b.text(i, val + 60, f"{val:,.0f}", ha="center", va="bottom", fontsize=22, color=INK)
    b.set_xticks(range(3), labs, fontsize=20)
    b.set_ylabel("decode tokens/s per GPU", fontsize=24)
    b.set_ylim(0, 6000)
    b.set_title("B300 at 35 tok/s per user, 5.8k in", fontsize=22, color=INK2, loc="right")
    save(fig, name)


if __name__ == "__main__":
    main()
