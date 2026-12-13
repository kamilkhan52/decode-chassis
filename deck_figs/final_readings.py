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
    # (label, low, high, matching-software value, four-year cost)
    cases = [("DeepSeek-R1\nHBM3E", r1, r1, r1 * f_r1, c3e),
             ("Qwen3 coding\nHBM4", qc["gpu_favourable_r1"], qc["primary"], qc["gpu_favourable_r1"] * f_r1, c4),
             ("Qwen3 long conv.\nHBM4", conv["bound_applied"], conv["primary_applied"],
              conv["bound_applied"] * f_r1, c4),
             ("Llama-70B chat, HBM3E\nTRT-class overheads*", ll["central_spec"], ll["central_spec"], ll["central_spec"], c3e)]
    plt.rcParams["hatch.linewidth"] = 2.5
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(14, 7.4), gridspec_kw=dict(height_ratios=[1.3, 1]))
    w = 0.27
    for i, (lab, lo, hi, sw, cost) in enumerate(cases):
        a1.bar(i - w, lo, w * 0.92, color=HBM, edgecolor=HBM, linewidth=2)
        if hi > lo + 1e-6:
            a1.bar(i - w, hi - lo, w * 0.92, bottom=lo, color=HBM_L, edgecolor=HBM, linewidth=2, hatch="//")
        a1.text(i - w, hi + 0.03, f"{lo:.2f}" if hi <= lo + 1e-6 else f"{lo:.2f}–\n{hi:.2f}", ha="center",
                va="bottom", fontsize=FS - 2, color=INK)
        a1.bar(i, sw, w * 0.92, color=SURFACE, edgecolor=HBM, linewidth=3)
        a1.text(i, sw + 0.03, "same" if abs(sw - hi) < 1e-6 else f"{sw:.2f}", ha="center", va="bottom",
                fontsize=FS - 2, color=INK)
        a1.bar(i + w, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE)
        k = cost / b300
        blo, bhi = lo * k, hi * k
        a2.bar(i - 0.14, blo, 0.26, color=HBM, edgecolor=HBM, linewidth=2)
        if bhi > blo + 1e-6:
            a2.bar(i - 0.14, bhi - blo, 0.26, bottom=blo, color=HBM_L, edgecolor=HBM, linewidth=2, hatch="//")
        a2.text(i - 0.14, bhi + 0.03, f"{blo:.2f}" if bhi <= blo + 1e-6 else f"{blo:.2f}–\n{bhi:.2f}", ha="center",
                va="bottom", fontsize=FS - 2, color=INK)
        a2.bar(i + 0.14, 1.0, 0.26, color=ORANGE, edgecolor=ORANGE)
    for a in (a1, a2):
        a.axhline(1.0, color=LIGHT, lw=2, zorder=0)
        a.set_xticks(range(len(cases)), [c[0] for c in cases], fontsize=FS - 2)
        a.tick_params(axis="y", labelsize=FS); a.tick_params(axis="x", pad=10)
    a1.set_ylim(0, 2.05)
    a1.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    a2.set_ylim(0, 1.25)
    a2.set_yticks([0, 0.5, 1.0])
    a1.set_ylabel("tokens per\nfour-year $ (B300 = 1)", fontsize=FS)
    a2.set_ylabel("tokens/s per\n10U box (B300 = 1)", fontsize=FS)
    a1.set_title("per four-year dollar", fontsize=FS, color=INK, loc="left")
    a2.set_title("in the same space, as modelled", fontsize=FS, color=INK, loc="left")
    from matplotlib.patches import Patch
    h = [Patch(facecolor=HBM, edgecolor=HBM, label="as modelled"),
         Patch(facecolor=HBM_L, edgecolor=HBM, hatch="//", label="range to the Qwen-family GPU advantage"),
         Patch(facecolor=SURFACE, edgecolor=HBM, linewidth=3, label="chassis software matching the GPU's"),
         Patch(facecolor=ORANGE, edgecolor=ORANGE, label="HGX B300")]
    fig.legend(handles=h, loc="upper center", fontsize=FS - 2, ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.0),
               labelcolor=INK)
    fig.tight_layout()
    fig.subplots_adjust(top=0.80, hspace=0.75, left=0.13)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()
