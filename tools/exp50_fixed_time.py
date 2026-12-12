"""EXP50 sensitivity D (fresh review, major 4): every fixed step term (per layer, per collective, per expert dispatch) × k on
both sides (B300 fit and chassis), k = 0.8 / 1.0 / 1.2; steady ratios (evaluator v5.7, serving term off) for HBM4 and HBM3E
per chip on Qwen3 at 35 / 50 / 75 tok/s and both Bailian windows' lengths; the B300 reference re-anchors to R1's measured
point (evaluator rule); amendment C's traffic adjustments held. Private GPU-reference cache per k.
Run: python3 -B tools/exp50_fixed_time.py       Output: results/EXP50/fixed_time.json
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
import model.chassis as MC  # noqa: E402

BASE_FIT = GB.fitted_params
WIN = {"bltraceA": (2151, 416), "blcoder": (5836, 796)}
FAMS = ("hbm4", "hbm3e")


def set_k(k):
    def fp():
        P = BASE_FIT()
        return replace(P, tau_layer=P.tau_layer * k, tau_coll=P.tau_coll * k, tau_a2a=P.tau_a2a * k)
    GB.fitted_params = fp
    MC.fitted_params = fp
    E.SETTING = ("mid", 53 * k, 1.0, 0.62)
    E.CACHE = ROOT / f"results/EXP50/fixed_time_gpu_cache_k{k}.json"
    if E.CACHE.exists():
        E.CACHE.unlink()


def steady(d, u, isl, osl):
    E.OSL, E.SERVING_TERM = osl, False
    try:
        r = E.score(d, [("qwen3_235b", "fp8", u, isl)])
    finally:
        E.OSL, E.SERVING_TERM = 1024, True
    k = [k for k in r if k.startswith("ratio_")]
    return r[k[0]] if k else None


def main():
    ar = json.loads((ROOT / "results/EXP50/applied_review.json").read_text())
    e47 = json.loads((ROOT / "results/EXP47/applied.json").read_text())["families"]
    out = {}
    for k in (1.0, 0.8, 1.2):
        set_k(k)
        for fam in FAMS:
            d = E.validate(json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["design"])
            for tr, (isl, osl) in WIN.items():
                for u in (35, 50, 75):
                    st = steady(d, u, isl, osl)
                    if u == 35:
                        a = e47[fam][tr]
                        adj = a["applied"] / a["steady_length_matched"]
                    else:
                        a = ar[fam][tr][f"u{u}"]
                        adj = a["applied"] / a["steady"]
                    out.setdefault(f"k{k}", {}).setdefault(fam, {}).setdefault(tr, {})[f"u{u}"] = dict(
                        steady=st, adjustment=adj, applied=st * adj if st else None)
            print(k, fam, {tr: {u: round(v["applied"] or 0, 3) for u, v in out[f"k{k}"][fam][tr].items()} for tr in WIN},
                  flush=True)
        (ROOT / "results/EXP50/fixed_time.json").write_text(json.dumps(out, indent=1))
    GB.fitted_params = BASE_FIT
    MC.fitted_params = BASE_FIT


if __name__ == "__main__":
    main()
