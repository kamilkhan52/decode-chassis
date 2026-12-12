"""EXP53 amendment A: speculative decoding (EAGLE-style head on the MTP draft path) on both sides for Qwen3-235B FP8 at
35 tok/s per user, current Qwen3 reference rule (R1-fitted model x R1's measured / model factor), strongest of with and
without drafts. Applied = EXP47 applied x steady(with drafts) / steady(without). Output results/EXP53/qwen3_spec.json.
Run: python3 -B tools/exp53_qwen3_spec.py
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp52_llama_b300 as X  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
import model.chassis as MC  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from search import evaluator as E  # noqa: E402

OUT = ROOT / "results" / "EXP53"
MODEL, U = "qwen3_235b", 35


def steady(d, tr, cache, P):
    isl, osl = X.TRS[tr]
    base_fp, base_cache = MC.fitted_params, E.CACHE
    MC.fitted_params, E.CACHE = (lambda: P), cache
    E.OSL, E.SERVING_TERM = osl, False
    try:
        r = E.score(d, [(MODEL, "fp8", U, isl)])
    finally:
        E.OSL, E.SERVING_TERM = 1024, True
        MC.fitted_params, E.CACHE = base_fp, base_cache
    k = [x for x in r if x.startswith(f"ratio_{MODEL}_{U}")]
    return r[k[0]] if k else None


def main():
    P0 = fitted_params()
    f = json.loads((X.OUT / "refs.json").read_text())[f"f_r1_{U}"]
    old = json.loads((ROOT / "results/PHASE7/speed_context_gpu_cache.json").read_text())
    ap = json.loads((ROOT / "results/EXP47/applied.json").read_text())["families"]
    base = OUT / "qwen3_cache_nospec.json"
    base.write_text(json.dumps(old, indent=1))
    out = dict(refs={}, families={})
    GB.MTP_MODELS = set(GB.MTP_MODELS) | {MODEL}
    for al in (0.5, 0.6, 0.7, 0.708, 0.8):
        P = replace(P0, mtp_alpha=al)
        cache = dict(old)
        for tr, (isl, osl) in X.TRS.items():
            m = best_at_target("b300", MODEL, "fp8", isl + osl / 2, isl + osl, 1 / U, P, mtp=True)
            k = f"{MODEL}|fp8|{U}|mid|{isl}"
            ref = max(8 * m["tok_s_gpu"] * f, old[k]["tok_s"])
            cache[k] = dict(old[k], tok_s=ref)
            out["refs"][f"a{al}|{tr}"] = dict(reference=ref, nospec=old[k]["tok_s"], ratio=ref / old[k]["tok_s"],
                                             layout=f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} d={m['draft']} B={m['batch']:.0f}")
            print(al, tr, out["refs"][f"a{al}|{tr}"], flush=True)
        cp = OUT / f"qwen3_cache_a{al}.json"
        cp.write_text(json.dumps(cache, indent=1))
        for fam in X.FAMS:
            d = E.validate(json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["design"])
            for tr in X.TRS:
                GB.MTP_MODELS = set(GB.MTP_MODELS) - {MODEL}
                s0 = steady(d, tr, base, P0)
                GB.MTP_MODELS = set(GB.MTP_MODELS) | {MODEL}
                s1 = steady(d, tr, cp, P)
                a0 = ap[fam][tr]["applied"]
                c = dict(steady_nospec=s0, steady_spec=s1, applied_exp47=a0, applied_spec=a0 * s1 / s0,
                         change=s1 / s0 - 1)
                out["families"].setdefault(fam, {})[f"a{al}|{tr}"] = c
                print(" ", fam, al, tr, round(s0, 3), round(a0, 3), "->", round(c["applied_spec"], 3),
                      f"{c['change']:+.1%}", flush=True)
    (OUT / "qwen3_spec.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
