"""EXP53: speculative decoding (EAGLE-style draft head, the MTP draft path of model/gpu_step.py) for Llama-3.1-70B on both
sides, with EXP52's reference rule. Preregistered: experiments/EXP53_llama_speculative_both_sides.md.
Run: python3 -B tools/exp53_llama_spec.py      Output: results/EXP53/spec.json
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp52_llama_b300 as X  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from search import evaluator as E  # noqa: E402

OUT = ROOT / "results" / "EXP53"
ALPHAS = (0.6, 0.708, 0.8)
CASES = [(u, tr) for u in (35, 50) for tr in X.TRS]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fj = json.loads((X.OUT / "fit.json").read_text())
    r52 = json.loads((X.OUT / "refs.json").read_text())
    a52 = json.loads((X.OUT / "applied.json").read_text())["families"]
    old = json.loads((ROOT / "results/PHASE7/speed_context_gpu_cache.json").read_text())
    P0 = fitted_params()
    GB.MTP_MODELS = set(GB.MTP_MODELS) | {"llama31_70b"}
    out = dict(alphas=ALPHAS, refs={}, families={})
    for al in ALPHAS:
        Ps = {"A": replace(P0, mtp_alpha=al),
              "B": replace(P0, tau_layer=fj["refit"]["tau_layer"], tau_coll=fj["refit"]["tau_coll"], mtp_alpha=al),
              "B_trt": replace(P0, tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"],
                               mtp_alpha=al)}
        cache = dict(old)
        for u, tr in CASES:
            isl, osl = X.TRS[tr]
            f = r52[f"f_r1_{u}"]
            row = {}
            for k, P in Ps.items():
                m = best_at_target("b300", "llama31_70b", "fp8", isl + osl / 2, isl + osl, 1 / u, P, mtp=True)
                row[k] = 8 * m["tok_s_gpu"] * f
                row[f"layout_{k}"] = f"tp{m['tp']} d={m['draft']} acc={m['accept']:.2f} B={m['batch']:.0f}"
            row["reference"] = max(row[k] for k in Ps)
            row["vs_exp52"] = row["reference"] / r52[f"{u}|{isl}|{osl}"]["reference"]
            out["refs"][f"a{al}|{u}|{tr}"] = row
            cache[f"llama31_70b|fp8|{u}|mid|{isl}"] = dict(old[f"llama31_70b|fp8|{u}|mid|{isl}"], tok_s=row["reference"])
            print(al, u, tr, round(row["reference"]), round(row["vs_exp52"], 3), row["layout_B_trt"], flush=True)
        cp = OUT / f"gpu_cache_a{al}.json"
        cp.write_text(json.dumps(cache, indent=1))
        for fam in X.FAMS:
            d = E.validate(json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["design"])
            for u, tr in CASES:
                c52 = a52[fam][f"{tr}|u{u}"]
                s = X.steady_eval(d, u, tr, cp, replace(P0, mtp_alpha=al), 53.0)
                c = dict(steady_spec=s, steady_exp52=c52["steady_new"], applied_exp52=c52["applied_new"],
                         applied_spec=c52["applied_new"] * s / c52["steady_new"])
                c["change"] = c["applied_spec"] / c["applied_exp52"] - 1
                out["families"].setdefault(fam, {})[f"a{al}|{tr}|u{u}"] = c
                print(" ", fam, al, tr, u, round(c["applied_exp52"], 3), "->", round(c["applied_spec"], 3),
                      f"{c['change']:+.1%}", flush=True)
            (OUT / "spec.json").write_text(json.dumps(out, indent=1))
    (OUT / "spec.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
