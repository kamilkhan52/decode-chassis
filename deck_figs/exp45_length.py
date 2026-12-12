"""Slide 65 figure (12 Dec): the HBM designs on real traffic with the steady ratio taken at each trace's own mean lengths
(review finding 1), tokens per four-year $ with the HGX B300 = 1, seller's margin 0.5. Groups: DeepSeek-R1 (Mooncake traces,
9-14k tokens in; results/EXP45/length_rescore.json r1.length_matched), Qwen3-235B Bailian chat (2.2k in) and coding (5.8k in)
(24k-request windows, arm C rows of the same file), and Llama-3.1-70B chat and coding if results/EXP46/length_rescore.json
exists (qualified windows only; others labelled 'not steady'); Llama from results/EXP52/applied.json (B300
reference calibrated on public Llama runs, 12 Dec): bars = results/EXP52/central.json applied_central,
dark ticks = without speculative decoding (EXP47 applied for Qwen3, EXP52 applied_central for Llama). [model x sim]  Run: python3 -B deck_figs/exp45_length.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L), ("hbm3e", "HBM3E per chip", HBM), ("gddr7_fanout", "GDDR7 via chiplets", BLUE)]


def main(name="exp45_length"):
    apply()
    q = json.loads((RES / "EXP45" / "length_rescore.json").read_text())["families"]
    ap = json.loads((RES / "EXP47" / "applied.json").read_text())["families"]   # EXP47 rule (11 Dec 23:48)
    # 12 Dec 02:40 (EXP53, Fable-reviewed): bars = speculative decoding on both sides (R1 always had MTP); ticks = the
    # earlier numbers without speculation on Qwen3 / Llama. Qwen3 alpha 0.6 (results/EXP53/qwen3_spec.json), Llama alpha
    # 0.708 [estimate] against the Llama-calibrated B300 (results/EXP52/central.json).
    qs = json.loads((RES / "EXP53" / "qwen3_spec.json").read_text())["families"]
    # 12 Dec 03:13 (EXP57, Fable-reviewed; vault Decisions 12 Dec 03:13): Qwen3 bars use the Qwen family's own same-layout
    # factor (1.33) as primary; dashed ticks = the GPU-favourable bound with DeepSeek-R1's factor (results/EXP57/applied.json).
    q57 = json.loads((RES / "EXP57" / "applied.json").read_text())["families"]
    r1b = {}
    lc = json.loads((RES / "EXP52" / "central.json").read_text())["families"]
    LL = (("bltraceA", "chat\n(2.2k in)"), ("blcoder", "coding\n(5.8k in)"))
    groups = [("DeepSeek-R1\n(9–14k in)", {k: q[k]["r1"]["length_matched"] for k, *_ in FAMS})]
    bounds = {}
    for tr, lab in LL:
        g = "Qwen3 " + lab
        groups.append((g, {k: q57[k][tr]["primary"] for k, *_ in FAMS}))
        bounds.update({(g, k): ap[k][tr]["applied"] for k, *_ in FAMS})
        r1b.update({(g, k): q57[k][tr]["gpu_favourable_r1"] for k, *_ in FAMS})
    for tr, lab in LL:
        g = "Llama-70B " + lab
        groups.append((g, {k: lc[k][f"{tr}|u35"]["applied_central_spec"] for k, *_ in FAMS}))
        bounds.update({(g, k): lc[k][f"{tr}|u35"]["applied_central"] for k, *_ in FAMS})
    fig, ax = plt.subplots(figsize=(17.0, 5.6))
    w = 0.26
    for gi, (lab, vals) in enumerate(groups):
        for j, (k, _, col) in enumerate(FAMS):
            v = vals.get(k)
            x = gi + (j - 1) * w
            if v:
                ax.bar(x, v, w * 0.92, color=col, edgecolor=HBM if "hbm" in k else BLUE, linewidth=2)
                bd = bounds.get((lab, k))
                # r29: every value label inside its bar at the base, clear of the ticks near the top
                ax.text(x, 0.04, f"{v:.2f}", ha="center", va="bottom", fontsize=20, color=INK if col == HBM_L else "white", zorder=5)
                if bd:
                    ax.plot([x - w * 0.42, x + w * 0.42], [bd, bd], color=INK, lw=4, solid_capstyle="butt")
                rb = r1b.get((lab, k))
                if rb:
                    ax.plot([x - w * 0.42, x + w * 0.42], [rb, rb], color=ORANGE, lw=4, ls=(0, (2, 1)), solid_capstyle="butt")
            else:
                ax.text(x, 0.05, "not\nsteady", ha="center", va="bottom", fontsize=18, color=INK, rotation=90)
    n = len(groups)
    ax.bar(n - 0.1, 1.0, w * 1.1, color=ORANGE, edgecolor=ORANGE)
    ax.text(n - 0.1, 1.03, "1.00", ha="center", va="bottom", fontsize=18, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n - 0.1], [g[0] for g in groups] + ["HGX\nB300"], fontsize=19)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 2.4)
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    hs = [Patch(facecolor=c, edgecolor=HBM if "hbm" in k else BLUE, linewidth=2, label=l) for k, l, c in FAMS]
    if bounds:
        hs.append(Line2D([0], [0], color=INK, lw=4, label="without speculative decoding"))
    if r1b:
        hs.append(Line2D([0], [0], color=ORANGE, lw=4, ls=(0, (2, 1)), label="Qwen3: B300 with R1's uplift (GPU-favourable)"))
    ax.legend(handles=hs, loc="upper left", fontsize=19, ncol=3, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
