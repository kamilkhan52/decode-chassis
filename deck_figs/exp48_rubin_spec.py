"""EXP48 addendum figure (15 Dec): the chassis against a modelled HGX Rubin NVL8 with speculative decoding on both sides,
tokens per four-year $ with HGX Rubin = 1 (bars at mid inputs, Rubin HBM 250 GB). [model, estimate]

Qwen3 bars are a RANGE (EXP60 ruling, neither end preferred; drawn as fam_a.fig_answer_bars does): solid to the value with the
B300 reference at DeepSeek-R1's uplift (x1.546, `<task>_gpu_favourable_r1`), hatched up to the value with the Qwen family's own
uplift (x1.33, `<task>_primary`), both from results/EXP48/rubin_spec.json designs.<family>.mid (= mid_by_cap['250']); drafts at
acceptance 0.6 on both sides. Whiskers on Qwen3 bars: lowest R1-uplift value to highest x1.33 value over the 54 input rows
(Rubin bandwidth, FP8, HBM 250/268/288 GB, price, power; rubin_spec.json band). R1 from results/EXP48/rubin.json (its multi-token
head was always on both sides; no range), whiskers over its 36 rows. The HGX B300 bar on the same scale is the same for both
uplift ends (Rubin / B300 tokens are both modelled; the uplift cancels).
Run: python3 -B deck_figs/exp48_rubin_spec.py
"""
import json

from matplotlib.patches import Patch

from style import BLUE, BLUE_L, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, ORANGE_L, RES, SURFACE, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L), ("hbm3e", "HBM3E per chip", HBM), ("gddr7_fanout", "GDDR7 via chiplets", BLUE)]
GROUPS = [("coding", "Qwen3 coding\n(5.8k in)"), ("chat", "Qwen3 chat\n(2.2k in)"), ("r1", "DeepSeek-R1\n(9–14k in)")]
FS = 20          # 20 pt = 28 px on the slide (figure shown at 1 inch = 100 px)


def edge(col):
    return HBM if col in (HBM, HBM_L) else BLUE


def hatch_fill(col):
    """Hatched-extension fill, as fam_a: light plum solid -> surface; dark plum -> light plum; blue -> light blue."""
    return {HBM_L: SURFACE, HBM: HBM_L, BLUE: BLUE_L}[col]


def data():
    s = json.loads((RES / "EXP48" / "rubin_spec.json").read_text())
    d = json.loads((RES / "EXP48" / "rubin.json").read_text())
    I = d["inputs"]
    c_b = I["b300_price"] + I["b300_kw"] * I["per_kw_4yr"]
    c_r = I["b300_price"] * I["price_x"]["mid"] + I["kw"]["mid"] * I["per_kw_4yr"]
    ts, t0 = s["tokens"]["bw_mid|fp8_mid"], d["tokens"]["bw_mid|fp8_mid"]
    out = {}
    for k, _ in GROUPS:
        if k == "r1":
            ratio = (t0["r1|conv"]["ratio"] * t0["r1|tool"]["ratio"]) ** 0.5
        else:
            ratio = ts[k]["ratio"]
        out[k] = dict(b300=c_r / (ratio * c_b))
        for f, _, _ in FAMS:
            if k == "r1":
                v = d["designs"][f]["mid"]["r1"]
                out[k][f] = dict(lo=v, hi=v, wlo=d["designs"][f]["band"]["r1"][0], whi=d["designs"][f]["band"]["r1"][1])
            else:
                D = s["designs"][f]
                lo, hi = D["mid"][f"{k}_gpu_favourable_r1"], D["mid"][f"{k}_primary"]
                assert lo == D["mid_by_cap"]["250"][f"{k}_gpu_favourable_r1"] and hi == D["mid_by_cap"]["250"][f"{k}_primary"]
                assert lo < hi, (f, k, lo, hi)
                out[k][f] = dict(lo=lo, hi=hi, wlo=D["band"][f"{k}_gpu_favourable_r1"][0], whi=D["band"][f"{k}_primary"][1],
                                 cap={c: (D["mid_by_cap"][c][f"{k}_gpu_favourable_r1"], D["mid_by_cap"][c][f"{k}_primary"])
                                      for c in ("250", "268", "288")})
    return out


def main(name="exp48_rubin_spec"):
    V = data()
    apply()
    plt.rcParams["hatch.linewidth"] = 2.0
    fig, ax = plt.subplots(figsize=(15.5, 5.4))
    w = 0.22
    for gi, (k, _) in enumerate(GROUPS):
        for j, (f, _, col) in enumerate(FAMS):
            r = V[k][f]
            x = gi + (j - 1.5) * w
            ax.bar(x, r["lo"], w * 0.9, color=col, edgecolor=edge(col), linewidth=2, zorder=3)
            if r["hi"] > r["lo"]:
                ax.bar(x, r["hi"] - r["lo"], w * 0.9, bottom=r["lo"], color=hatch_fill(col), edgecolor=edge(col),
                       linewidth=2, hatch="//", zorder=3)
            ax.plot([x, x], [r["wlo"], r["whi"]], color=INK2, lw=1.6, zorder=4)
            for yy in (r["wlo"], r["whi"]):
                ax.plot([x - 0.035, x + 0.035], [yy, yy], color=INK2, lw=1.6, zorder=4)
            txt = f"{r['lo']:.2f}" if r["hi"] == r["lo"] else f"{r['lo']:.2f}–\n{r['hi']:.2f}"
            ax.text(x, r["whi"] + 0.03, txt, ha="center", va="bottom", fontsize=FS, color=INK, linespacing=1.0)
        x = gi + 1.5 * w
        b = V[k]["b300"]
        ax.bar(x, b, w * 0.9, color=ORANGE_L, edgecolor=ORANGE, linewidth=2, zorder=3)
        ax.text(x, b + 0.03, f"{b:.2f}", ha="center", va="bottom", fontsize=FS, color=INK)
    n = len(GROUPS)
    xr = n - 1 + 1.5 * w + 0.3
    ax.bar(xr, 1.0, w * 1.2, color=ORANGE, edgecolor=ORANGE, zorder=3)
    ax.text(xr, 1.03, "1.00", ha="center", va="bottom", fontsize=FS, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [xr], [g[1] for g in GROUPS] + ["HGX Rubin\n(modelled)"], fontsize=FS)
    ax.tick_params(axis="x", length=0)
    ax.set_xlim(-0.5, xr + 0.2)
    ax.set_ylabel("tokens per four-year $\n(HGX Rubin = 1)", fontsize=FS)
    ax.tick_params(axis="y", labelsize=FS)
    ax.set_ylim(0, 1.95)
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    hs = [Patch(facecolor=c, edgecolor=edge(c), linewidth=2, label=l) for f, l, c in FAMS]
    hs += [Patch(facecolor=ORANGE_L, edgecolor=ORANGE, linewidth=2, label="HGX B300"),
           Patch(facecolor=ORANGE, edgecolor=ORANGE, label="HGX Rubin = 1"),
           Patch(facecolor=SURFACE, edgecolor=HBM, hatch="//", linewidth=2,
                 label="hatched: Qwen3 range, B300 uplift\n×1.55 (solid end) to ×1.33, neither preferred")]
    ax.legend(handles=hs, loc="upper right", bbox_to_anchor=(1.0, 1.04), fontsize=FS - 1, ncol=3, frameon=False,
              handlelength=1.2, columnspacing=1.0, labelspacing=0.35)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.3)
    fig.text(0.01, 0.01, "drafts on both sides · bars: Rubin HBM 250 GB, mid inputs · whiskers: lowest to highest over Rubin"
             " bandwidth, FP8,\nHBM 250–288 GB, price and power (Qwen3: from the low end with R1's uplift to the high end"
             " with ×1.33)", fontsize=FS - 1, color=INK2, linespacing=1.1)
    save(fig, name, tight=False)
    for k in ("coding", "chat"):
        for f in ("hbm4", "hbm3e"):
            cap = V[k][f]["cap"]
            print(f"{f} {k}: R1-uplift end {cap['288'][0]:.3f}-{cap['250'][0]:.3f}, x1.33 end {cap['288'][1]:.3f}-"
                  f"{cap['250'][1]:.3f} (Rubin HBM 288-250 GB)")
    print({k: {f: (round(v["lo"], 3), round(v["hi"], 3)) if isinstance(v, dict) else round(v, 3)
               for f, v in V[k].items()} for k in V})


if __name__ == "__main__":
    main()
