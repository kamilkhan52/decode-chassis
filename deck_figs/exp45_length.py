"""Slide 65 figure (12 Dec): the HBM designs on real traffic with the steady ratio taken at each trace's own mean lengths
(review finding 1), tokens per four-year $ with the HGX B300 = 1, seller's margin 0.5. Groups: DeepSeek-R1 (Mooncake traces,
9-14k tokens in; results/EXP45/length_rescore.json r1.length_matched), Qwen3-235B Bailian chat (2.2k in) and coding (5.8k in)
(24k-request windows, arm C rows of the same file), and Llama-3.1-70B chat and coding if results/EXP46/length_rescore.json
exists (qualified windows only; others labelled 'not steady'); Llama from results/EXP52/applied.json (B300
reference calibrated on public Llama runs, 12 Dec): bars = results/EXP52/central.json applied_central,
dark ticks = applied_gpu_favourable (B300 with DeepSeek-R1's measured / model factor borrowed). [model x sim]  Run: python3 -B deck_figs/exp45_length.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save

FAMS = [("hbm4", "HBM4 per chip", HBM_L), ("hbm3e", "HBM3E per chip", HBM), ("gddr7_fanout", "GDDR7 via chiplets", BLUE)]


def main(name="exp45_length"):
    apply()
    q = json.loads((RES / "EXP45" / "length_rescore.json").read_text())["families"]
    ap = json.loads((RES / "EXP47" / "applied.json").read_text())["families"]   # EXP47 rule (11 Dec 23:48)
    groups = [("DeepSeek-R1\n(9–14k in)", {k: q[k]["r1"]["length_matched"] for k, *_ in FAMS}),
              ("Qwen3 chat\n(2.2k in)", {k: ap[k]["bltraceA"]["applied"] for k, *_ in FAMS}),
              ("Qwen3 coding\n(5.8k in)", {k: ap[k]["blcoder"]["applied"] for k, *_ in FAMS})]
    lp = RES / "EXP46" / "length_rescore.json"
    LL = (("bltraceA", "Llama-70B chat\n(2.2k in)"), ("blcoder", "Llama-70B coding\n(5.8k in)"))
    bounds = {}
    if lp.exists():
        la = json.loads((RES / "EXP47" / "llama_table.json").read_text())["applied"]   # EXP47 amendment A rule
        e49 = RES / "EXP51" / "applied_llama.json"          # EXP51 (12 Dec): steady-window p99 TTFT rule (replaces EXP49's)
        if not e49.exists():
            e49 = RES / "EXP49" / "applied_p90_2000.json"   # EXP49 (12 Dec): TTFT-limited goodput, all Llama cells
        if e49.exists():
            la = {k: {tr: (v if v["qualified"] else None) for tr, v in row.items()}
                  for k, row in json.loads(e49.read_text())["families"].items()}
        e52 = RES / "EXP52" / "central.json"                # EXP52 after review (12 Dec): Llama-calibrated B300, parity
        if e52.exists():
            la = {k: {tr: dict(applied=row[f"{tr}|u35"]["applied_central"],
                               bound=row[f"{tr}|u35"]["applied_gpu_favourable"]) for tr in ("bltraceA", "blcoder")}
                  for k, row in json.loads(e52.read_text())["families"].items()}
            bounds.update({(lab, k): la[k][tr]["bound"] for tr, lab in LL for k in la})
        for tr, lab in LL:
            groups.append((lab, {k: (la.get(k, {}).get(tr) or {}).get("applied") for k, *_ in FAMS}))
    fig, ax = plt.subplots(figsize=(17.0, 5.6))
    w = 0.26
    for gi, (lab, vals) in enumerate(groups):
        for j, (k, _, col) in enumerate(FAMS):
            v = vals.get(k)
            x = gi + (j - 1) * w
            if v:
                ax.bar(x, v, w * 0.92, color=col, edgecolor=HBM if "hbm" in k else BLUE, linewidth=2)
                ax.text(x, v + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=18, color=INK)
                bd = bounds.get((lab, k))
                if bd:
                    ax.plot([x - w * 0.42, x + w * 0.42], [bd, bd], color=INK, lw=4, solid_capstyle="butt")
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
        hs.append(Line2D([0], [0], color=INK, lw=4, label="Llama, B300 with R1's uplift"))
    ax.legend(handles=hs, loc="upper left", fontsize=19, ncol=4, frameon=False)
    save(fig, name)


if __name__ == "__main__":
    main()
