"""Slide 'final_readings' figure (13 Dec, research; final report draft 2, docs/final_report.md Summary and Section 2.4).
Four cases, each against the HGX B300 = 1 (orange bar), at 35 tok/s per user, speculation on both sides, margin 0.5:
left, decode tokens per four-year $ with the chassis software as modelled (solid to the GPU-favourable end of the range,
hatched to the other end) and with chassis software matching the B300's measured advantage over our model (outlined);
right, decode tokens per second per box (same 10U) as modelled = per-$ ratio x chassis four-year cost / B300 four-year cost.
Sources [sim, model x sim]: DeepSeek-R1 results/EXP44/hook/hook.jsonl corrected_r1 (HBM3E seed); Qwen3 coding
results/EXP57/applied.json (hbm4 blcoder gpu_favourable_r1 .. primary); Qwen3 long conversation results/EXP66/applied.json
(hbm4 spec 0.6 bound_applied .. primary_applied); Llama-70B chat results/EXP63/llama50_spec.json (hbm3e|bltraceA|u35|a0.708
central_spec); R1 factor f_r1 from results/EXP57/applied.json; costs from search/evaluator.py (v5.7 seeds) and
model/split_decode.py GPU_PRICE / GPU_KW.
Run: python3 -B deck_figs/final_readings.py
"""
import importlib.util
import json
import sys

from style import HBM, HBM_L, INK, LIGHT, ORANGE, RES, SURFACE, apply, plt, save

sys.path.insert(0, str(RES.parent))
from search import evaluator as E  # noqa: E402
from model.split_decode import GPU_KW, GPU_PRICE  # noqa: E402

FS = 22


def four_year(seed):
    spec = importlib.util.spec_from_file_location(seed, RES.parent / "search" / "seeds" / "v57" / f"{seed}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    s = E.score(m.design())
    return m.design(), s["price_usd"] + s["power_kw_provisioned"] * E.PER_KW_4YR


def main(name="final_readings"):
    apply()
    b300 = GPU_PRICE["mid"] + GPU_KW * E.PER_KW_4YR
    d3e, c3e = four_year("a_hbm3e")
    _, c4 = four_year("b_hbm4")
    q = json.loads((RES / "EXP57" / "applied.json").read_text())
    f_r1 = q["f_r1"]
    hook = [json.loads(l) for l in (RES / "EXP44" / "hook" / "hook.jsonl").read_text().splitlines() if l.strip()]
    r1 = next(h["corrected_r1"] for h in hook if h.get("design") == d3e and h.get("corrected_r1"))
    qc = q["families"]["hbm4"]["blcoder"]
    conv = json.loads((RES / "EXP66" / "applied.json").read_text())["families"]["hbm4"]["spec"]["0.6"]
    ll = json.loads((RES / "EXP63" / "llama50_spec.json").read_text())["cells"]["hbm3e|bltraceA|u35|a0.708"]
    # (label, low, high, value if the chassis matched the B300's x1.55 lead over our model, four-year cost, HBM4?)
    cases = [("DeepSeek-R1\nHBM3E", r1, r1, r1 * f_r1, c3e, False),
             ("Qwen3 coding\nHBM4 9 × 7", qc["gpu_favourable_r1"], qc["primary"], qc["gpu_favourable_r1"] * f_r1, c4, True),
             ("Qwen3 long conv.\nHBM4 9 × 7", conv["bound_applied"], conv["primary_applied"],
              conv["bound_applied"] * f_r1, c4, True),
             ("Llama-70B chat, HBM3E\nTRT-class overheads*", ll["central_spec"], ll["central_spec"], ll["central_spec"], c3e,
              False)]
    plt.rcParams["hatch.linewidth"] = 2.5
    # r38 visual M1: drawn at the slide box in slide inches (16.5 x 5.4 in = 1650 x 540 px, 1 pt = 1.39 px), so 18 pt = 25 px.
    # To fit a wide, short box the two panels sit side by side with horizontal bars and share the case labels on the left.
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(16.5, 5.4), sharey=True)
    w = 0.28
    LFS = FS   # value labels: 18 pt = 25 px on the slide

    def rng(ax, y, lo, hi, bh, h4):
        """Solid to the R1-uplift (GPU-favourable) end, hatched to the x1.33 end; r37 G5: HBM4 light plum, HBM3E dark."""
        ax.barh(y, lo, bh, color=HBM_L if h4 else HBM, edgecolor=HBM, linewidth=2)
        if hi > lo + 1e-6:
            ax.barh(y, hi - lo, bh, left=lo, color=SURFACE if h4 else HBM_L, edgecolor=HBM, linewidth=2, hatch="//")
        one = abs(hi - lo) < 0.005
        ax.text(hi + 0.025 * ax.get_xlim()[1], y, f"{lo:.2f}" if one else f"{lo:.2f}–{hi:.2f}",
                ha="left", va="center", fontsize=LFS, color=INK)

    a1.set_xlim(0, 2.0)
    a2.set_xlim(0, 1.25)
    for i, (lab, lo, hi, sw, cost, h4) in enumerate(cases):
        rng(a1, -i + w, lo, hi, w * 0.9, h4)
        a1.barh(-i, sw, w * 0.9, color=SURFACE, edgecolor=HBM, linewidth=3)
        a1.text(sw + 0.05, -i, f"{sw:.2f}", ha="left", va="center", fontsize=LFS, color=INK)
        a1.barh(-i - w, 1.0, w * 0.9, color=ORANGE, edgecolor=ORANGE)
        k = cost / b300
        rng(a2, -i + 0.15, lo * k, hi * k, 0.28, h4)
        a2.barh(-i - 0.15, 1.0, 0.28, color=ORANGE, edgecolor=ORANGE)
    for a in (a1, a2):
        a.axvline(1.0, color=LIGHT, lw=2, zorder=0)
        a.tick_params(axis="x", labelsize=FS, pad=3); a.tick_params(axis="y", length=0, pad=6)
    a1.set_yticks([-i for i in range(len(cases))], [c[0] for c in cases], fontsize=FS, linespacing=0.95)
    a1.set_ylim(-len(cases) + 0.5, 0.5)
    a1.set_xticks([0, 0.5, 1.0, 1.5])   # no "2.0" beside the next panel's "0"
    a2.set_xticks([0, 0.5, 1.0])
    a1.set_xlabel("tokens per four-year $ (B300 = 1)", fontsize=FS, labelpad=2)
    a2.set_xlabel("tokens/s per 10U box (B300 = 1)", fontsize=FS, labelpad=2)
    a1.set_title("per four-year dollar (builder's margin 0.5)", fontsize=FS + 1, color=INK, loc="left", pad=4)
    a2.set_title("in the same space, as modelled", fontsize=FS + 1, color=INK, loc="left", pad=4)
    from matplotlib.patches import Patch
    h = [Patch(facecolor=HBM, edgecolor=HBM, label="HBM3E, as modelled"),
         Patch(facecolor=HBM_L, edgecolor=HBM, linewidth=2, label="HBM4 9 × 7, as modelled"),
         Patch(facecolor=SURFACE, edgecolor=HBM, linewidth=3,
               label="if the chassis matched the B300's ×1.55 lead"),
         Patch(facecolor=HBM_L, edgecolor=HBM, hatch="//",
               label="hatched: B300 uplift ×1.55 to ×1.33, neither end preferred"),
         Patch(facecolor=ORANGE, edgecolor=ORANGE, label="HGX B300")]
    kw = dict(fontsize=FS, frameon=False, labelcolor=INK, handlelength=1.4, handletextpad=0.45, columnspacing=1.0,
              borderaxespad=0, borderpad=0)
    fig.legend(handles=[h[0], h[1], h[4]], loc="upper left", ncol=3, bbox_to_anchor=(0.004, 0.99), **kw)
    fig.legend(handles=[h[2], h[3]], loc="upper left", ncol=2, bbox_to_anchor=(0.004, 0.925), **kw)
    fig.subplots_adjust(left=0.215, right=0.99, top=0.79, bottom=0.155, wspace=0.05)  # r39: labels and x titles were clipped
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
