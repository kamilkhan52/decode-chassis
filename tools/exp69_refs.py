"""EXP69: HGX B300 references with speculative decoding for the v5.8 search objective (search/evaluator.py SPEC_CACHE).

Qwen3-235B FP8 and Llama-3.1-70B FP8, EAGLE-style drafts (depth 0..3, best wins) at acceptance alpha, 35 and 50 tok/s per user,
at the search lengths (8k in / 1k out) and the two Bailian window lengths. GPU-favourable bound, the rules of EXP53:
  Qwen3: max(R1-fitted model with drafts x R1's measured / model factor, the no-draft reference);
  Llama: max over the current fit and EXP52's two Llama refits, each with drafts, x R1's measured / model factor.
Run: python3 -B tools/exp69_refs.py      Output: results/EXP69/gpu_ref_spec.json (rerun skips finished keys)
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import model.gpu_baseline as GB  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from search import evaluator as E  # noqa: E402

LENGTHS = [(8192, 1024), (2151, 416), (5836, 796)]
ALPHAS = {"qwen3_235b": (0.5, 0.6, 0.7, 0.8), "llama31_70b": (0.6, 0.708, 0.8)}
SPEEDS = (35, 50)


def main():
    out = json.loads(E.SPEC_CACHE.read_text()) if E.SPEC_CACHE.exists() else {}
    r52 = json.loads((ROOT / "results/EXP52/refs.json").read_text())
    fj = json.loads((ROOT / "results/EXP52/fit.json").read_text())
    P0 = fitted_params()
    GB.MTP_MODELS = set(GB.MTP_MODELS) | set(ALPHAS)
    for model, alphas in ALPHAS.items():
        for al in alphas:
            Ps = {"A": replace(P0, mtp_alpha=al)}
            if model == "llama31_70b":
                for k in ("refit", "refit_trt"):
                    Ps[k] = replace(P0, tau_layer=fj[k]["tau_layer"], tau_coll=fj[k]["tau_coll"], mtp_alpha=al)
            for u in SPEEDS:
                f = r52[f"f_r1_{u}"]
                for isl, osl in LENGTHS:
                    key = E.spec_key(model, "fp8", u, isl, osl, al)
                    if key in out:
                        continue
                    row = {}
                    for k, P in Ps.items():
                        m = best_at_target("b300", model, "fp8", isl + osl / 2, isl + osl, 1 / u, P, mtp=True)
                        row[k] = dict(tok_s=8 * m["tok_s_gpu"] * f if m else 0.0,
                                      layout=(f"tp{m['tp']} ep{m['ep']} d={m['draft']} acc={m['accept']:.2f} "
                                              f"B={m['batch']:.0f}") if m else None)
                    P_no = {k: replace(P, mtp_alpha=0.0) for k, P in Ps.items()}
                    nospec = 0.0
                    for k, P in P_no.items():
                        GB.MTP_MODELS = set(GB.MTP_MODELS) - {model}
                        m = best_at_target("b300", model, "fp8", isl + osl / 2, isl + osl, 1 / u, P, mtp=True)
                        GB.MTP_MODELS = set(GB.MTP_MODELS) | {model}
                        nospec = max(nospec, 8 * m["tok_s_gpu"] * f if m else 0.0)
                    best = max(row, key=lambda k: row[k]["tok_s"])
                    out[key] = dict(tok_s=max(row[best]["tok_s"], nospec), from_fit=best, layout=row[best]["layout"],
                                    nospec_tok_s=nospec, r1_factor=f)
                    print(key, round(out[key]["tok_s"]), best, row[best]["layout"], "x no-draft",
                          round(out[key]["tok_s"] / nospec, 3), flush=True)
                    E.SPEC_CACHE.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
