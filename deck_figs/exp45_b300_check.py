"""EXP45 review figure: is the B300 we compare against strong enough on Qwen3-235B? Output tokens/s per GPU, two panels.
Left: maximum load, 1k in / 8k out, FP4, 4 GPUs: NVIDIA's TensorRT-LLM 1.2.1 page [vendor spec] against AISim's B300 [sim]
(results/EXP45/aisim_vendor.json). Right: Qwen3-235B FP8 at 35 tok/s per user, 8k in / 1k out: AISim's B300
(results/EXP45/fixed8k.json), our step model (same file, AISim ÷ model), and the reference every ratio uses (step model ×
DeepSeek-R1's measured ÷ model factor; results/S1/gpu_ref_v2.json). Run: python3 -B deck_figs/exp45_b300_check.py
"""
import json

from style import INK, INK2, ORANGE, ORANGE_L, RES, apply, plt, save


def main(name="exp45_b300_check"):
    apply()
    v = json.loads((RES / "EXP45" / "aisim_vendor.json").read_text())
    f8 = json.loads((RES / "EXP45" / "fixed8k.json").read_text())
    ref = json.loads((RES / "S1" / "gpu_ref_v2.json").read_text())["qwen3_235b|fp8|35|mid"]["tok_s"] / 8
    aisim = f8["cells"]["gpu"]["output_tok_s"] / 8
    model = aisim / f8["gpu_aisim_over_model"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(16.0, 5.6), gridspec_kw=dict(width_ratios=[1.0, 1.15]))
    w = 0.36
    for i, (k, lab) in enumerate([("r1", "DeepSeek-R1"), ("qwen3", "Qwen3-235B")]):
        for j, (val, col, hatch) in enumerate([(v[k]["page"], ORANGE, None), (v[k]["best_per_gpu"], ORANGE_L, "//")]):
            x = i + (j - 0.5) * w
            a.bar(x, val, w * 0.92, color=col, edgecolor=ORANGE, linewidth=2, hatch=hatch)
            a.text(x, val + 120, f"{val:,.0f}", ha="center", va="bottom", fontsize=22, color=INK)
    a.set_xticks([0, 1], ["DeepSeek-R1", "Qwen3-235B"])
    a.set_ylabel("output tokens/s per GPU", fontsize=24)
    a.set_ylim(0, 9200)
    a.set_title("Maximum load, 1k in / 8k out, FP4", fontsize=24, color=INK2, loc="left")
    from matplotlib.patches import Patch
    a.legend(handles=[Patch(facecolor=ORANGE, edgecolor=ORANGE, label="NVIDIA published"),
                      Patch(facecolor=ORANGE_L, edgecolor=ORANGE, hatch="//", label="AISim B300")],
             loc="upper left", fontsize=21, ncol=2, frameon=False)
    labs = ["AISim\nB300", "our step\nmodel", "reference used\nin every ratio"]
    vals = [aisim, model, ref]
    for i, (val, col, hatch) in enumerate(zip(vals, [ORANGE_L, ORANGE_L, ORANGE], ["//", None, None])):
        b.bar(i, val, 0.62, color=col, edgecolor=ORANGE, linewidth=2, hatch=hatch)
        b.text(i, val + 60, f"{val:,.0f}", ha="center", va="bottom", fontsize=22, color=INK)
    b.set_xticks(range(3), labs, fontsize=22)
    b.set_ylabel("output tokens/s per GPU", fontsize=24)
    b.set_ylim(0, 4700)
    b.set_title("Qwen3-235B at 35 tok/s per user, 8k/1k", fontsize=24, color=INK2, loc="right")
    save(fig, name)


if __name__ == "__main__":
    main()
