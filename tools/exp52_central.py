"""EXP52 after its fresh review (results/EXP52/review_2026-12-12.md): Llama-3.1-70B with the Llama-calibrated B300 model as the
central reference (C_trt: TRT-only refit, no borrowed R1 factor) and the chassis at overhead parity (per-layer and
per-collective times = the same refit), and the same with speculative decoding on both sides (EAGLE-style head, alpha from
EXP52_ALPHA, default 0.708; uncapped after the Fable review of EXP53; central.json for 0.708, central_a<alpha>.json otherwise).
50 tok/s: B300 traffic factor = max over the qualified B300 variants' factors (factors only, review m4).
Run: python3 -B tools/exp52_central.py       Output: results/EXP52/central.json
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

OUT = ROOT / "results" / "EXP52"
CAP = {35: 1e9, 50: 1e9}      # Fable review of EXP53 (B1): no cap; acceptance band instead
ALPHA = float(__import__("os").environ.get("EXP52_ALPHA", "0.708"))


def main():
    R = ROOT / "results"
    fj = json.loads((OUT / "fit.json").read_text())
    rf = json.loads((OUT / "refs.json").read_text())
    old = json.loads((R / "PHASE7/speed_context_gpu_cache.json").read_text())
    a52 = json.loads((OUT / "applied.json").read_text())["families"]
    e51 = json.loads((R / "EXP51/applied_llama.json").read_text())["families"]
    e50 = json.loads((R / "EXP50/llama_u50_v2.json").read_text())
    rt = json.loads((OUT / "ref_table_u50.json").read_text())
    P0 = fitted_params()
    Pt = replace(P0, tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"], mtp_alpha=ALPHA)
    tau = fj["refit_trt"]["tau_layer"] * 1e6
    refs, cache0, cache1 = {}, dict(old), dict(old)
    for u in (35, 50):
        for tr, (isl, osl) in X.TRS.items():
            k = f"llama31_70b|fp8|{u}|mid|{isl}"
            c0 = rf[f"{u}|{isl}|{osl}"]["C_trt"]
            GB.MTP_MODELS = set(GB.MTP_MODELS) | {"llama31_70b"}
            m = best_at_target("b300", "llama31_70b", "fp8", isl + osl / 2, isl + osl, 1 / u, Pt, mtp=True)
            GB.MTP_MODELS = set(GB.MTP_MODELS) - {"llama31_70b"}
            g = 8 * m["tok_s_gpu"] / c0
            refs[f"{u}|{tr}"] = dict(C_trt=c0, spec_model=8 * m["tok_s_gpu"], gain_b300=g, gain_b300_capped=min(g, CAP[u]),
                                     spec_layout=f"tp{m['tp']} d={m['draft']} B={m['batch']:.0f}")
            cache0[k] = dict(old[k], tok_s=c0)
            cache1[k] = dict(old[k], tok_s=8 * m["tok_s_gpu"])
    p0, p1 = OUT / "gpu_cache_central.json", OUT / f"gpu_cache_central_spec_a{ALPHA}.json"
    p0.write_text(json.dumps(cache0, indent=1))
    p1.write_text(json.dumps(cache1, indent=1))
    out = dict(rule="central: B300 = Llama-calibrated model (C_trt), chassis at overhead parity; spec: both sides, gains "
                    "capped at measured Blackwell MTP gains", cap=CAP, alpha=ALPHA, refs=refs, families={})
    for fam in X.FAMS:
        d = E.validate(json.loads((R / f"EXP45/armC_{fam}.json").read_text())["design"])
        for u in (35, 50):
            for tr in X.TRS:
                c52 = a52[fam][f"{tr}|u{u}"]
                s0 = X.steady_eval(d, u, tr, p0, replace(Pt, mtp_alpha=P0.mtp_alpha), tau)
                GB.MTP_MODELS = set(GB.MTP_MODELS) | {"llama31_70b"}
                s1 = X.steady_eval(d, u, tr, p1, Pt, tau)
                GB.MTP_MODELS = set(GB.MTP_MODELS) - {"llama31_70b"}
                rr = refs[f"{u}|{tr}"]
                g_ch = s1 * rr["spec_model"] / (s0 * rr["C_trt"])
                if u == 35:
                    a = e51[fam][tr]
                    app0 = a["applied"] * s0 / a["steady"]            # same traffic factors as EXP51
                else:
                    x = e50["families"][fam][tr]
                    fs = [e50[k][f"factor_{tr}"] for k in (e50["gpu_best"][tr], "gpu_e47_table", f"gpu_ref_{tr}")
                          if e50[k].get(f"qualified_{tr}")]
                    if rt.get(f"gpu_ref_{tr}", {}).get(f"qualified_{tr}"):
                        fs.append(rt[f"gpu_ref_{tr}"][f"factor_{tr}"])
                    app0 = s0 * x["chassis_factor"] / max(fs)
                app1 = app0 * min(g_ch, CAP[u]) / rr["gain_b300_capped"]
                c = dict(steady_central=s0, applied_central=app0, gain_chassis=g_ch, applied_central_spec=app1,
                         applied_gpu_favourable=c52["applied_new"])
                out["families"].setdefault(fam, {})[f"{tr}|u{u}"] = c
                print(fam, tr, u, {k: round(v, 2) for k, v in c.items()}, flush=True)
    print({k: {kk: (round(vv, 2) if isinstance(vv, float) else vv) for kk, vv in v.items()} for k, v in refs.items()})
    (OUT / ("central.json" if ALPHA == 0.708 else f"central_a{ALPHA}.json")).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
