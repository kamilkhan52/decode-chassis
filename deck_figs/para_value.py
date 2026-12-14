"""Slide 'para_value' figure (13 Dec, paradigm section; split from para_cost in deck review r34): half the tokens for half the
four-year cost. Qwen3-235B coding traffic, decode only (prefill runs elsewhere and is not counted), speculative decoding on both
sides, 35 tokens/s per user, seller's margin 0.5 (price = twice build cost). Every bar is normalised to the HGX B300 = 1 (B300
bar drawn):
  four-year cost   = chassis (price + provisioned kW x $6,297) / B300 ($425k + 14 kW x $6,297)  [model; search/evaluator.py]
  tokens per 10U box = per-$ ratio x four-year cost ratio (docs/final_report.md Section 2.4)    [model x sim]
  tokens per four-year $: HBM3E 9 x 8 results/EXP57/applied.json hbm3e blcoder gpu_favourable_r1 .. primary;
                          HBM4 9 x 6 results/EXP54/partB.json applied blcoder applied_r1_bound .. applied_primary  [model x sim]
Range (hatched): the B300 is credited with its measured advantage over our model, x1.546 (DeepSeek-R1, results/EXP57 f_r1;
solid end) to x1.33 (Qwen family, f_primary); neither end preferred (ORCH_NOTES r30). The cost bars have no range.
Values come from deck_figs/para_cost.py data(), which asserts them against the files.
Run: python3 -B deck_figs/para_value.py   (from ~/decode-chassis)
"""
import json

from matplotlib.patches import Patch

from para_cost import close, data
from style import HBM, HBM_L, INK, INK2, ORANGE, RES, apply, plt, save

FS = 22


def main(name="para_value"):
    e3, e4, b300, per_usd, per_box, (k3, k4) = data()
    q = json.loads((RES / "EXP57" / "applied.json").read_text())
    f_lo, f_hi = q["f_primary"], q["f_r1"]
    close(f_lo, 1.33, 0.006, "Qwen-family B300 uplift"); close(f_hi, 1.546, 0.001, "R1 B300 uplift")
    apply()
    plt.rcParams["hatch.linewidth"] = 2.2
    fig = plt.figure(figsize=(15.6, 4.4))
    ax = fig.add_axes([0.085, 0.29, 0.905, 0.49])
    groups = [("four-year cost\n(lower is better)", {"hbm3e": (k3, k3), "hbm4": (k4, k4)}),
              ("tokens/s per 10U box", per_box),
              ("tokens per four-year $", per_usd)]
    w = 0.40
    ax.bar(0, 1.0, w * 0.9, color=ORANGE, edgecolor=ORANGE)
    ax.text(0, 1.03, "1", ha="center", va="bottom", fontsize=FS - 2, color=INK)
    for g, (glab, vals) in enumerate(groups, start=1):
        for j, key in enumerate(("hbm3e", "hbm4")):
            lo, hi = vals[key]
            x = g + (j - 0.5) * w
            ax.bar(x, lo, w * 0.9, color=HBM if key == "hbm3e" else HBM_L, edgecolor=HBM, lw=1.8)   # r37 G5
            if hi > lo + 0.005:
                ax.bar(x, hi - lo, w * 0.9, bottom=lo, color="white", edgecolor=HBM, hatch="//", lw=1.8)
            ax.text(x, hi + 0.03, f"{lo:.2f}" if hi - lo < 0.005 else f"{lo:.2f}–{hi:.2f}", ha="center", va="bottom",
                    fontsize=FS - 3, color=INK)
            ax.text(x, -0.07, "HBM3E" if key == "hbm3e" else "HBM4", ha="center", va="top", fontsize=FS - 3, color=INK2)
    ax.axhline(1.0, color=INK2, lw=1.5, zorder=0)
    ax.set_xticks(range(4), ["HGX B300"] + [g[0] for g in groups], fontsize=FS - 1)
    ax.tick_params(axis="x", length=0, pad=42)
    for t in ax.get_xticklabels():
        t.set_va("top")
    ax.set_xlim(-0.4, 3.55)
    ax.set_ylim(0, 1.3)
    ax.set_yticks([0, 0.5, 1.0], ["0", "0.5", "1"], fontsize=FS - 2)
    ax.set_ylabel("HGX B300 = 1", fontsize=FS - 1)
    h0 = [Patch(facecolor=HBM, edgecolor=HBM, label="our HBM3E chassis: 9 chips × 8 stacks"),
          Patch(facecolor=HBM_L, edgecolor=HBM, lw=1.8, label="our HBM4 chassis: 9 chips × 6 stacks")]
    fig.legend(handles=h0, loc="upper left", bbox_to_anchor=(0.075, 1.0), ncol=2, fontsize=FS - 4, frameon=False,
               handlelength=1.4, labelcolor=INK, columnspacing=2.0)
    h = [Patch(facecolor="white", edgecolor=HBM, hatch="//",
               label=f"hatched: B300 credited ×{f_hi:.2f} (DeepSeek-R1 gap, solid end) to ×{f_lo:.2f} (Qwen gap) over our model; "
                     "neither end preferred")]
    fig.legend(handles=h, loc="upper left", bbox_to_anchor=(0.075, 0.92), ncol=1, fontsize=FS - 4, frameon=False,
               handlelength=1.4, labelcolor=INK)
    save(fig, name, tight=False)
    # the one-line chain on the slide face (lead): why ×1.15 the bandwidth gives under half the tokens (HBM3E design)
    g = json.loads((RES / "EXP68" / "analysis.json").read_text())
    c = g["designs"]["hbm3e"]["cases"]["qwen3_coding"]
    bw = e3["b"]["bw_total_tbs"] / g["b300_bw_tbs"]
    close(bw, 1.152, 0.001, "HBM3E box bandwidth vs B300")
    gap = [c["by_reference"][k]["b300_reference_tok_per_tbs"] / c["chassis_tok_per_tbs"] for k in ("qwen_end", "r1_end")]
    close(gap[0], 2.37, 0.006, "tokens per TB/s gap, Qwen end"); close(gap[1], 2.77, 0.006, "R1 end")
    for lo_hi, g_ in zip(per_box["hbm3e"], gap[::-1]):
        close(bw / g_, lo_hi, 0.002, "bandwidth / gap reproduces tokens per box")
    f = c["factor"]
    close(f["E"], 1.333, 0.0005, "nine chips"); close(f["C"], 1.189, 0.0005, "memory efficiency"); close(f["A"], 1.14, 0.0005, "compute per byte")
    print("chain: bandwidth x%.2f; gap x%.2f-%.2f = B300 x%.2f-%.2f, nine chips x%.2f, memory eff x%.2f, compute/byte x%.2f, rest"
          % (bw, gap[0], gap[1], f_lo, f_hi, f["E"], f["C"], f["A"]))
    print("cost", round(k3, 3), round(k4, 3), "per box", per_box, "per $", per_usd, "uplift", f_lo, f_hi)


if __name__ == "__main__":
    main()
