"""EXP69 addendum 3 (15 Dec): HBM3E winners at the central Qwen3 (EXP57 x1.3256) and Llama (EXP52 C_trt) references.
Run: python3 -B tools/exp69_alt_refs.py  ->  results/EXP69/alt_refs.json"""
import json, math, sys
from dataclasses import replace
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import model.gpu_baseline as GB
from model.gpu_baseline import best_at_target, fitted_params
from search import evaluator as E

E.enable_spec()
F_R1 = json.loads((ROOT / "results/EXP52/refs.json").read_text())["f_r1_35"]
F_Q = json.loads((ROOT / "results/EXP57/applied.json").read_text())["f_primary"]
fj = json.loads((ROOT / "results/EXP52/fit.json").read_text())
P0 = fitted_params()
Pt = replace(P0, tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"])
GB.MTP_MODELS = set(GB.MTP_MODELS) | {"llama31_70b"}


def llama_ctrt(isl, osl, u=35, al=0.708):
    m = best_at_target("b300", "llama31_70b", "fp8", isl + osl / 2, isl + osl, 1 / u, replace(Pt, mtp_alpha=al), mtp=True)
    spec = 8 * m["tok_s_gpu"] if m else 0.0
    GB.MTP_MODELS = set(GB.MTP_MODELS) - {"llama31_70b"}
    m0 = best_at_target("b300", "llama31_70b", "fp8", isl + osl / 2, isl + osl, 1 / u, replace(Pt, mtp_alpha=0.0), mtp=True)
    GB.MTP_MODELS = set(GB.MTP_MODELS) | {"llama31_70b"}
    nos = 8 * m0["tok_s_gpu"] if m0 else 0.0
    return max(spec, nos), dict(spec=spec, nospec=nos, layout=(f"tp{m['tp']} d={m['draft']} B={m['batch']:.0f}") if m else None)


orig = E.spec_reference
cache = E._spec_cache(E.SPEC_CACHE.stat().st_mtime_ns)
ctrt = {}


def make_ref(qwen_central, llama_central):
    def ref(model, prec, u, scen, isl, alpha):
        g = dict(orig(model, prec, u, scen, isl, alpha))
        if model == "qwen3_235b" and qwen_central:
            g["tok_s"] *= F_Q / F_R1
        if model == "llama31_70b" and llama_central:
            if isl not in ctrt:
                ctrt[isl] = llama_ctrt(isl, E.OSL)
            g["tok_s"] = ctrt[isl][0]
        return g
    return ref


L = json.loads((ROOT / "results/EXP69/leaders.json").read_text())
out = dict(f_r1_35=F_R1, f_qwen=F_Q, designs={})
for name in ("hbm3e_mesh", "hbm3e_torus"):
    d = E.validate(dict(L[name], flop_per_byte=330.0))
    out["designs"][name] = {}
    for arm, (q, l) in dict(stored=(0, 0), qwen_central=(1, 0), llama_central=(0, 1), both_central=(1, 1)).items():
        E.spec_reference = make_ref(q, l)
        r = E.score(d)
        out["designs"][name][arm] = {k: v for k, v in r.items() if k == "combined_score" or k.startswith("ratio_")}
        print(name, arm, out["designs"][name][arm], flush=True)
E.spec_reference = orig
stored_llama = {k: v for k, v in cache.items() if k.startswith("llama31_70b|fp8|35|") and k.endswith("a0.708")}
out["llama_ref"] = dict(stored={k: round(v["tok_s"]) for k, v in stored_llama.items()},
                        c_trt={str(k): dict(tok_s=round(v[0]), **{kk: (round(vv) if isinstance(vv, float) else vv) for kk, vv in v[1].items()}) for k, v in ctrt.items()})
(ROOT / "results/EXP69/alt_refs.json").write_text(json.dumps(out, indent=1))
