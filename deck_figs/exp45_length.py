"""Slide 65 figure (12 Dec): the HBM designs on real traffic with the steady ratio taken at each trace's own mean lengths
(review finding 1), tokens per four-year $ with the HGX B300 = 1, seller's margin 0.5. Groups: DeepSeek-R1 (Mooncake traces,
9-14k tokens in; results/EXP45/length_rescore.json r1.length_matched), Qwen3-235B Bailian chat (2.2k in) and coding (5.8k in)
(24k-request windows, arm C rows of the same file), and Llama-3.1-70B chat and coding if results/EXP46/length_rescore.json
exists (qualified windows only; others labelled 'not steady'); Llama from results/EXP52/applied.json (B300
reference calibrated on public Llama runs, 12 Dec): bars = results/EXP52/central.json applied_central,
dark ticks = without speculative decoding (EXP47 applied for Qwen3, EXP52 applied_central for Llama).
r30 (EXP60 ruling, 12 Dec 03:58): Qwen3 bars are a range, solid to the B300-with-R1's-uplift value (EXP57 gpu_favourable_r1),
hatched to the x 1.33 value (EXP57 primary), neither end preferred; Llama bars keep the Llama-calibrated B300 and carry orange
dashed ticks at the R1-uplift bound (results/EXP63/llama50_spec.json bound_spec, u35, a0.708). [model x sim]  Run: python3 -B deck_figs/exp45_length.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, RES, SURFACE, apply, plt, save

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
    # Llama: R1's uplift on the B300 is the GPU-favourable bound (EXP65 ruling); speculation on both sides, acceptance 0.708,
    # 35 tok/s/user (results/EXP63/llama50_spec.json bound_spec; its central_spec equals EXP52 applied_central_spec).
    c63 = json.loads((RES / "EXP63" / "llama50_spec.json").read_text())["cells"]
    lb = {}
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
        for k, *_ in FAMS:
            cell = c63[f"{k}|{tr}|u35|a0.708"]
            assert abs(cell["central_spec"] - lc[k][f"{tr}|u35"]["applied_central_spec"]) < 0.002, (k, tr)
            lb[(g, k)] = cell["bound_spec"]
    # r31 (visual major 1): the figure is shown 1,481 px wide, so every text is >= 22 pt; bars widened to 0.33 per group slot
    # and the B300 bar moved in so the base labels fit inside their bars.
    fig, ax = plt.subplots(figsize=(17.0, 6.5))
    w = 0.33
    for gi, (lab, vals) in enumerate(groups):
        for j, (k, _, col) in enumerate(FAMS):
            v = vals.get(k)
            x = gi + (j - 1) * w
            if v:
                ec = HBM if "hbm" in k else BLUE
                rb = r1b.get((lab, k))
                tc = INK if col == HBM_L else "white"
                if rb:   # Qwen3 (EXP60 ruling): a range, neither end preferred: solid to R1's uplift, hatched to x 1.33
                    lo, hi = min(rb, v), max(rb, v)
                    ax.bar(x, lo, w * 0.96, color=col, edgecolor=ec, linewidth=2)
                    ax.bar(x, hi - lo, w * 0.96, bottom=lo, facecolor=SURFACE if col == HBM_L else col,
                           alpha=1.0 if col == HBM_L else 0.4, hatch="//", edgecolor=ec, linewidth=2)
                    # r31: three lines ("0.83 / to / 0.97") so the 22 pt label stays clear of the bar edges
                    ax.text(x, 0.03, f"{lo:.2f}\nto\n{hi:.2f}", ha="center", va="bottom", fontsize=22, color=tc, zorder=5,
                            linespacing=0.88)
                else:
                    ax.bar(x, v, w * 0.96, color=col, edgecolor=ec, linewidth=2)
                    # r29: every value label inside its bar at the base, clear of the ticks near the top
                    ax.text(x, 0.04, f"{v:.2f}", ha="center", va="bottom", fontsize=22, color=tc, zorder=5)
                bd = bounds.get((lab, k))
                if bd:
                    ax.plot([x - w * 0.42, x + w * 0.42], [bd, bd], color=INK, lw=4, solid_capstyle="butt")
                lbv = lb.get((lab, k))
                if lbv:
                    ax.plot([x - w * 0.42, x + w * 0.42], [lbv, lbv], color=ORANGE, lw=4.5, ls=(0, (2, 1)),
                            dash_capstyle="butt", zorder=6)
            else:
                ax.text(x, 0.05, "not\nsteady", ha="center", va="bottom", fontsize=22, color=INK, rotation=90)
    n = len(groups)
    xb = n - 0.22
    ax.bar(xb, 1.0, w, color=ORANGE, edgecolor=ORANGE)
    ax.text(xb, 1.03, "1.00", ha="center", va="bottom", fontsize=22, color=INK)
    ax.set_xlim(-0.55, xb + 0.25)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [xb], [g[0] for g in groups] + ["HGX\nB300"], fontsize=22)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 2.75)
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    hs = [Patch(facecolor=c, edgecolor=HBM if "hbm" in k else BLUE, linewidth=2, label=l) for k, l, c in FAMS]
    if bounds:
        hs.append(Line2D([0], [0], color=INK, lw=4, label="no speculative decoding"))
    leg = ax.legend(handles=hs, loc="upper left", fontsize=22, ncol=4, frameon=False, labelcolor=INK,
                    bbox_to_anchor=(-0.01, 1.04), handlelength=1.5, columnspacing=1.0, handletextpad=0.5)
    ax.add_artist(leg)
    h2 = []
    if r1b:
        h2.append(Patch(facecolor=SURFACE, edgecolor=INK2, hatch="//", linewidth=2,
                        label="hatched: range of the B300's uplift (R1's × 1.55 to × 1.33), neither end preferred"))
    if lb:
        h2.append(Line2D([0], [0], color=ORANGE, lw=4.5, ls=(0, (2, 1)),
                         label="orange dashed: Llama B300 with R1's uplift (GPU-favourable bound)"))
    ax.legend(handles=h2, loc="upper left", fontsize=22, ncol=1, frameon=False, labelcolor=INK,
              bbox_to_anchor=(-0.01, 0.905), handlelength=1.5, handletextpad=0.5)
    save(fig, name)


if __name__ == "__main__":
    main()
