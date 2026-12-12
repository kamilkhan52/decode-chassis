"""EXP52: calibrate the HGX B300 reference for Llama-3.1-70B FP8 on public InferenceX Llama runs (B200, H200).
Preregistered: experiments/EXP52_llama_b300_calibration.md.
Run: python3 -B tools/exp52_llama_b300.py fit        -> results/EXP52/fit.json (residuals, refit, held-out H200)
"""
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402

OUT = ROOT / "results" / "EXP52"
C.set_lengths("measured")


def llama_points():
    return [r for r in C.load_points("none") if r["model"] == "llama31_70b" and r["prec"] == "fp8"]


def resid(pts, P):
    return np.array([math.log(C.predict(r, P).tpot / r["tpot"]) for r in pts])


def stats(res):
    a = np.expm1(res)
    return dict(n=len(res), median_log_bias=float(np.median(res)), median_ratio=float(np.exp(np.median(res))),
                median_abs_err=float(np.median(np.abs(a))), p90_abs_err=float(np.percentile(np.abs(a), 90)))


def groups(pts, res):
    g = {}
    for r, e in zip(pts, res):
        g.setdefault(f"{r['hw']}|{r['framework']}|tp{r['tp']}", []).append(e)
    return {k: stats(np.array(v)) for k, v in sorted(g.items())}


def fit():
    P0 = fitted_params()
    pts = llama_points()
    b200 = [r for r in pts if r["hw"] == "b200"]
    h200 = [r for r in pts if r["hw"] == "h200"]
    out = dict(params_current=dict(tau_layer=P0.tau_layer, tau_coll=P0.tau_coll, tau_hidden_exp=P0.tau_hidden_exp),
               n_b200=len(b200), n_h200=len(h200))
    r0b, r0h = resid(b200, P0), resid(h200, P0)
    out["current"] = dict(b200=stats(r0b), h200=stats(r0h), by_group=groups(b200 + h200, np.concatenate([r0b, r0h])))

    def mk(v):
        return replace(P0, tau_layer=math.exp(v[0]), tau_coll=math.exp(v[1]))
    sol = least_squares(lambda v: resid(b200, mk(v)), np.log([P0.tau_layer, P0.tau_coll]),
                        bounds=(np.log([1e-7, 1e-7]), np.log([1e-3, 1e-3])))
    P1 = mk(sol.x)
    r1b, r1h = resid(b200, P1), resid(h200, P1)
    out["refit"] = dict(tau_layer=P1.tau_layer, tau_coll=P1.tau_coll, b200=stats(r1b), h200_heldout=stats(r1h),
                        by_group=groups(b200 + h200, np.concatenate([r1b, r1h])))
    # TRT-only refit (the stronger framework) as a variant
    trt = [r for r in b200 if r["framework"] == "trt"]
    sol2 = least_squares(lambda v: resid(trt, mk(v)), np.log([P0.tau_layer, P0.tau_coll]),
                         bounds=(np.log([1e-7, 1e-7]), np.log([1e-3, 1e-3])))
    P2 = mk(sol2.x)
    out["refit_trt"] = dict(tau_layer=P2.tau_layer, tau_coll=P2.tau_coll, b200_trt=stats(resid(trt, P2)),
                            h200_heldout=stats(resid(h200, P2)))
    (OUT / "fit.json").write_text(json.dumps(out, indent=1))
    return out


CASES = [(u, isl, osl) for u in (35, 50) for isl, osl in ((8192, 1024), (2151, 416), (5836, 796))]


def b200_frontier(isl, osl, u, framework=None):
    """Measured B200 Llama FP8 aggregated frontier: best output tok/s per GPU with median TPOT <= 1/u (InferenceX)."""
    raw = json.loads((C.RAW / "bench_Llama-3.3-70B-Instruct-FP8.json").read_text())
    best = None
    for x in raw:
        m = x["metrics"]
        if (x["hardware"], x["precision"], x["isl"], x["osl"], x["spec_method"]) != ("b200", "fp8", isl, osl, "none"):
            continue
        if framework and x["framework"] != framework:
            continue
        if m.get("median_tpot") and m["median_tpot"] <= 1 / u and m.get("output_tput_per_gpu"):
            if best is None or m["output_tput_per_gpu"] > best["tok_s_gpu"]:
                best = dict(tok_s_gpu=m["output_tput_per_gpu"], tpot_ms=m["median_tpot"] * 1e3, tp=x["decode_tp"],
                            conc=x["conc"], framework=x["framework"])
    return best


def refs():
    import run_exp03 as R
    from model.gpu_baseline import best_at_target
    R.measured_frontier.__dict__.pop("pts", None)
    P0 = fitted_params()
    fj = json.loads((OUT / "fit.json").read_text())
    Pb = replace(P0, tau_layer=fj["refit"]["tau_layer"], tau_coll=fj["refit"]["tau_coll"])
    Pt = replace(P0, tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"])
    out = {}
    for u in (35, 50):
        fr1 = R.gpu_side("deepseek_v3", "fp4", u, P0)["model_correction"]
        out[f"f_r1_{u}"] = fr1
    for u, isl, osl in CASES:
        row = {}
        for name, P in (("current", P0), ("refit", Pb), ("refit_trt", Pt)):
            for hw in ("b300", "b200"):
                m = best_at_target(hw, "llama31_70b", "fp8", isl + osl / 2, isl + osl, 1 / u, P, mtp=True)
                row[f"model_{hw}_{name}"] = 8 * m["tok_s_gpu"]
                row[f"layout_{hw}_{name}"] = f"tp{m['tp']} B={m['batch']:.0f}"
        f = out[f"f_r1_{u}"]
        row["A"] = row["model_b300_current"] * f
        row["B"] = row["model_b300_refit"] * f
        row["B_trt"] = row["model_b300_refit_trt"] * f
        row["C"] = row["model_b300_refit"]
        row["C_trt"] = row["model_b300_refit_trt"]
        meas = b200_frontier(isl, osl, u) if (isl, osl) == (8192, 1024) else None
        row["b200_measured_agg"] = meas
        if meas:
            for k in ("A", "B", "B_trt", "C", "C_trt"):
                row[f"{k}_over_b200_meas"] = row[k] / (8 * meas["tok_s_gpu"])
        row["reference"] = max(row["A"], row["B"], row["B_trt"])
        row["reference_from"] = max(("A", "B", "B_trt"), key=lambda k: row[k])
        out[f"{u}|{isl}|{osl}"] = row
    (OUT / "refs.json").write_text(json.dumps(out, indent=1))
    return out

TRS = {"bltraceA": (2151, 416), "blcoder": (5836, 796)}
FAMS = ("hbm4", "hbm3e", "gddr7_fanout")


def steady_eval(d, u, tr, cache, P_chassis=None, tau_us=None):
    """Evaluator steady ratio (serving term off) at the window's mean lengths, against the reference cache given."""
    from search import evaluator as E
    import model.chassis as MC
    isl, osl = TRS[tr]
    base_fp, base_set, base_cache = MC.fitted_params, E.SETTING, E.CACHE
    if P_chassis is not None:
        MC.fitted_params = lambda: P_chassis
        E.SETTING = ("mid", tau_us, 1.0, 0.62)
    E.CACHE = cache
    E.OSL, E.SERVING_TERM = osl, False
    try:
        r = E.score(d, [("llama31_70b", "fp8", u, isl)])
    finally:
        E.OSL, E.SERVING_TERM = 1024, True
        MC.fitted_params, E.SETTING, E.CACHE = base_fp, base_set, base_cache
    k = [x for x in r if x.startswith(f"ratio_llama31_70b_{u}")]
    return r[k[0]] if k else None


def apply():
    from search import evaluator as E
    R = ROOT / "results"
    rf = json.loads((OUT / "refs.json").read_text())
    fj = json.loads((OUT / "fit.json").read_text())
    old = json.loads((R / "PHASE7/speed_context_gpu_cache.json").read_text())
    # Private reference caches: the current one (reproduction) and the EXP52 one (max(A, B, B_trt))
    cur_c, new_c = OUT / "gpu_cache_current.json", OUT / "gpu_cache_exp52.json"
    cur_c.write_text(json.dumps(old, indent=1))
    new = dict(old)
    for u in (35, 50):
        for tr, (isl, osl) in TRS.items():
            new[f"llama31_70b|fp8|{u}|mid|{isl}"] = dict(old[f"llama31_70b|fp8|{u}|mid|{isl}"],
                                                         tok_s=rf[f"{u}|{isl}|{osl}"]["reference"])
    new_c.write_text(json.dumps(new, indent=1))
    P0 = fitted_params()
    Psym = replace(P0, tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"])
    tau_sym = fj["refit_trt"]["tau_layer"] * 1e6
    e51 = json.loads((R / "EXP51/applied_llama.json").read_text())["families"]
    e50 = json.loads((R / "EXP50/llama_u50_v2.json").read_text())
    out = dict(rule="reference = max(A, B, B_trt) (EXP52); chassis unchanged (primary) or per-layer/collective refit too "
                    "(symmetric)", families={})
    for fam in FAMS:
        d = E.validate(json.loads((R / f"EXP45/armC_{fam}.json").read_text())["design"])
        row = {}
        for tr, (isl, osl) in TRS.items():
            for u in (35, 50):
                ro = old[f"llama31_70b|fp8|{u}|mid|{isl}"]["tok_s"]
                rn = rf[f"{u}|{isl}|{osl}"]["reference"]
                s_cur = steady_eval(d, u, tr, cur_c)
                s_new = steady_eval(d, u, tr, new_c)
                s_sym = steady_eval(d, u, tr, new_c, Psym, tau_sym)
                c = dict(ref_old=ro, ref_new=rn, steady_reproduced=s_cur, steady_new=s_new, steady_symmetric=s_sym)
                if u == 35:
                    a0 = e51[fam][tr]["applied"]
                    c.update(steady_published=e51[fam][tr]["steady"], applied_old=a0,
                             applied_new=a0 * s_new / s_cur)
                else:
                    x = e50["families"][fam][tr]
                    cf, best = x["chassis_factor"], e50["gpu_best"][tr]
                    V = {}
                    for k in (best, "gpu_e47_table", f"gpu_ref_{tr}"):
                        v = e50[k]
                        if v.get(f"factor_{tr}") and v.get(f"qualified_{tr}"):
                            V[k] = max(rn * v[f"factor_{tr}"], v["cells"][f"{tr}|trace"]["output_tok_s"])
                    rt = OUT / "ref_table_u50.json"      # the preregistered check: table rebuilt with Llama overheads
                    if rt.exists():
                        v = json.loads(rt.read_text()).get(f"gpu_ref_{tr}", {})
                        if v.get(f"factor_{tr}") and v.get(f"qualified_{tr}"):
                            V["exp52_ref_table"] = max(rn * v[f"factor_{tr}"], v["cells"][f"{tr}|trace"]["output_tok_s"])
                    w = max(V, key=V.get)
                    c.update(steady_published=x["steady"], applied_old=x["applied"], b300_variants=V, binding=w,
                             applied_new=s_new * cf * rn / V[w])
                c["applied_symmetric"] = c["applied_new"] * s_sym / s_new
                c["change"] = c["applied_new"] / c["applied_old"] - 1
                row[f"{tr}|u{u}"] = c
                print(fam, tr, u, {k: round(v, 3) for k, v in c.items() if isinstance(v, float) and v < 100}, flush=True)
        out["families"][fam] = row
    (OUT / "applied.json").write_text(json.dumps(out, indent=1))
    return out


def points():
    """Per-point measured and predicted TPOT (figure data): current, refit, refit_trt parameters."""
    P0 = fitted_params()
    fj = json.loads((OUT / "fit.json").read_text())
    Ps = {"current": P0, "refit": replace(P0, tau_layer=fj["refit"]["tau_layer"], tau_coll=fj["refit"]["tau_coll"]),
          "refit_trt": replace(P0, tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"])}
    rows = []
    for r in llama_points():
        row = {k: r[k] for k in ("hw", "framework", "tp", "conc", "isl", "osl")}
        row["tpot_ms_measured"] = r["tpot"] * 1e3
        for k, P in Ps.items():
            row[f"tpot_ms_{k}"] = C.predict(r, P).tpot * 1e3
        rows.append(row)
    (OUT / "points.json").write_text(json.dumps(rows, indent=1))
    return rows



if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:2] == ["refs"]:
        o = refs()
        for k, v in o.items():
            print(k, v if isinstance(v, float) else {kk: (round(vv) if isinstance(vv, float) and vv > 10 else (round(vv, 3) if isinstance(vv, float) else vv)) for kk, vv in v.items()})
    if sys.argv[1:2] == ["points"]:
        points()
    if sys.argv[1:2] == ["apply"]:
        apply()
    if sys.argv[1:2] == ["fit"]:
        o = fit()
        print(json.dumps({k: o[k] for k in ("params_current", "n_b200", "n_h200")}, indent=0))
        for k in ("current", "refit", "refit_trt"):
            print(k, {kk: vv for kk, vv in o[k].items() if kk != "by_group"})
        for g, s in o["current"]["by_group"].items():
            print(g, s["n"], round(s["median_ratio"], 3), "->", round(o["refit"]["by_group"][g]["median_ratio"], 3))
