"""EXP74 part A: per-user speed on the speculation basis (evaluator v5.8 objective, drafts on both sides).

Designs: EXP69 HBM3E full mesh of 8 and 9-chip torus at 330 FLOP/byte, EXP69's HBM4 torus leader, EXP45 arm-C seeds (HBM4,
HBM3E, GDDR7 via chiplets). Speeds 20/35/50/75 tok/s per user on the four search workloads. B300 references built with the v5.8
rule (tools/exp69_refs.py) at each speed into copies of the caches under results/EXP74 (shared caches untouched).
Central reading: Qwen3 x F_Q / F_R1(35) (EXP57, constant over speed, stated assumption), Llama at EXP52's C_trt at each speed.
Top per-user speed: highest speed on a grid at which each design / the B300 (model with drafts, no factor) still has a layout.
Preregistered: experiments/EXP74_speed_and_whole_request_spec.md.
Run: python3 -B tools/exp74_speed_spec.py     Output: results/EXP74/speed.json (rerun skips finished cells)
"""
import json
import shutil
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import model.gpu_baseline as GB  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from search import evaluator as E  # noqa: E402

R = ROOT / "results"
D = R / "EXP74"
OUT = D / "speed.json"
SPEEDS = (20, 35, 50, 75)
FLOOR_GRID = (20, 35, 50, 75, 100, 125) + tuple(range(150, 460, 10))
ALPHA = E.SPEC_DEFAULT
WORKLOADS = [("deepseek_v3", "fp4", 8192), ("qwen3_235b", "fp8", 8192), ("llama31_70b", "fp8", 8192),
             ("deepseek_v32", "fp4", 131072)]


def designs():
    L = json.loads((R / "EXP69/leaders.json").read_text())
    out = {"hbm3e_mesh8_330": dict(L["hbm3e_mesh"], flop_per_byte=330.0),
           "hbm3e_torus9_330": dict(L["hbm3e_torus"], flop_per_byte=330.0),
           "hbm4_torus9_210": dict(L["hbm4_torus"])}
    for f in ("hbm4", "hbm3e", "gddr7_fanout"):
        out[f"seed_{f}"] = json.loads((R / f"EXP45/armC_{f}.json").read_text())["design"]
    return {k: E.validate(v) for k, v in out.items()}


def with_mtp(models, on, fn):
    s = set(GB.MTP_MODELS)
    GB.MTP_MODELS = (s | set(models)) if on else (s - set(models))
    try:
        return fn()
    finally:
        GB.MTP_MODELS = s


def build_refs(out):
    """v5.8 GPU-favourable references at every speed (exp69_refs rule) and Llama C_trt (central)."""
    import calibrate_gpu as C
    import run_exp03 as RX
    C.set_lengths("measured")          # as search/evaluator.gpu_reference and EXP52 (first run omitted it: factor +6 %)
    fj = json.loads((R / "EXP52/fit.json").read_text())
    P0 = fitted_params()
    spec = json.loads(E.SPEC_CACHE.read_text())
    refs = out.setdefault("refs", {})
    for u in SPEEDS:
        fk = f"f_r1_{u}"
        if fk not in refs:
            RX.measured_frontier.__dict__.pop("pts", None)
            g = RX.gpu_side("deepseek_v3", "fp4", u, P0)
            refs[fk] = g["model_correction"]
            refs[f"r1_detail_{u}"] = {k: g[k] for k in ("gpu_tok_s", "gpu_model_tok_s", "gpu_measured_tok_s", "gpu_layout")}
        f = refs[fk]
        for model, al in ALPHA.items():
            key = E.spec_key(model, "fp8", u, 8192, 1024, al)
            Ps = {"A": replace(P0, mtp_alpha=al)}
            if model == "llama31_70b":
                for k in ("refit", "refit_trt"):
                    Ps[k] = replace(P0, tau_layer=fj[k]["tau_layer"], tau_coll=fj[k]["tau_coll"], mtp_alpha=al)
            if key not in spec or "exp74" not in spec[key]:
                row = {}
                for k, P in Ps.items():
                    m = with_mtp([model], True, lambda: best_at_target("b300", model, "fp8", 8192 + 512, 9216, 1 / u, P, mtp=True))
                    m0 = with_mtp([model], False, lambda: best_at_target("b300", model, "fp8", 8192 + 512, 9216, 1 / u,
                                                                        replace(P, mtp_alpha=0.0), mtp=True))
                    row[k] = dict(spec=8 * m["tok_s_gpu"] if m else 0.0, nospec=8 * m0["tok_s_gpu"] if m0 else 0.0,
                                  layout=(f"tp{m['tp']} ep{m['ep']} d={m['draft']} B={m['batch']:.0f}") if m else None)
                best = max(row, key=lambda k: max(row[k]["spec"], row[k]["nospec"]))
                tok = max(max(v["spec"], v["nospec"]) for v in row.values()) * f
                new = dict(tok_s=tok, from_fit=best, layout=row[best]["layout"], r1_factor=f,
                           nospec_tok_s=max(v["nospec"] for v in row.values()) * f, fits=row, exp74=True)
                if key in spec:
                    new["exp69_tok_s"] = spec[key]["tok_s"]
                spec[key] = new
                if model == "llama31_70b":
                    refs[f"llama_ctrt_{u}"] = max(row["refit_trt"]["spec"], row["refit_trt"]["nospec"])
                print("ref", key, round(tok), best, row[best]["layout"],
                      "exp69" if "exp69_tok_s" in new else "", round(new.get("exp69_tok_s", 0)), flush=True)
                E.SPEC_CACHE.write_text(json.dumps(spec, indent=1))
                OUT.write_text(json.dumps(out, indent=1))
    return refs


def score_speeds(out, ds):
    F_R1_35 = json.loads((R / "EXP52/refs.json").read_text())["f_r1_35"]
    F_Q = json.loads((R / "EXP57/applied.json").read_text())["f_primary"]
    refs = out["refs"]
    orig = E.spec_reference
    res = out.setdefault("designs", {})
    for name, d in ds.items():
        for u in SPEEDS:
            ck = f"u{u}"
            row = res.setdefault(name, {})
            if ck in row:
                continue
            cases = [(m, p, u) if isl == 8192 else (m, p, u, isl) for m, p, isl in WORKLOADS]
            E.spec_reference = orig
            r = E.score(d, cases)
            fav = {k: v for k, v in r.items() if k == "combined_score" or k.startswith("ratio_")}

            def central(model, prec, uu, scen, isl, alpha):
                g = dict(orig(model, prec, uu, scen, isl, alpha))
                if model == "qwen3_235b":
                    g["tok_s"] *= F_Q / F_R1_35
                if model == "llama31_70b":
                    g["tok_s"] = refs[f"llama_ctrt_{uu}"]
                return g
            E.spec_reference = central
            rc = E.score(d, cases)
            E.spec_reference = orig
            cen = {k: v for k, v in rc.items() if k == "combined_score" or k.startswith("ratio_")}
            row[ck] = dict(gpu_favourable=fav, central=cen, error=r.get("error"))
            OUT.write_text(json.dumps(out, indent=1))
            print(name, ck, fav, "| central", cen.get("combined_score"), flush=True)


def floors(out, ds):
    """Highest speed on FLOOR_GRID with a feasible layout, per workload (chassis at the v5.8 setting; B300 model with drafts)."""
    from model.chassis import chassis_params, evaluate as ev_layout
    P0 = fitted_params()
    fl = out.setdefault("top_speed", {})
    # B300
    if "b300" not in fl:
        fl["b300"] = {}
        for model, prec, isl in WORKLOADS:
            al = ALPHA.get(model)
            P = replace(P0, mtp_alpha=al) if al else P0
            mods = [model] if al else []
            best, lay = None, None
            for u in FLOOR_GRID:
                m = with_mtp(mods, True, lambda: best_at_target("b300", model, prec, isl + 512, isl + 1024, 1 / u, P, mtp=True))
                if m:
                    best, lay = u, f"tp{m['tp']} ep{m['ep']} d={m['draft']} B={m['batch']:.0f} tok/s/GPU={m['tok_s_gpu']:.0f}"
            fl["b300"][model + ("" if isl == 8192 else f"|{isl}")] = dict(top=best, layout_at_top=lay)
            print("floor b300", model, isl, best, lay, flush=True)
        OUT.write_text(json.dumps(out, indent=1))
    _, tau, cf, em = E.SETTING
    for name, d in ds.items():
        if name in fl:
            continue
        b, I = E.build_design(d, "mid")
        P = chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
        fl[name] = {}
        for model, prec, isl in WORKLOADS:
            al = ALPHA.get(model)
            Pc = E.serving_params(P) if isl <= E.TERM_MAX_ISL else P
            if al:
                Pc = replace(Pc, mtp_alpha=al)
            from model.gpu_baseline import drafts_for
            dr = E.SPEC_DRAFTS if al else drafts_for(model, True)
            best, lay = None, None
            for u in FLOOR_GRID:
                ev = ev_layout(b, model, prec, isl, 1024, 1 / u, Pc, drafts=dr)
                if ev:
                    best = u
                    lay = {k: ev.get(k) for k in ("layout", "tok_s", "batch", "draft") if k in ev}
            fl[name][model + ("" if isl == 8192 else f"|{isl}")] = dict(top=best, at_top=lay)
            print("floor", name, model, isl, best, flush=True)
        OUT.write_text(json.dumps(out, indent=1))


def strict20(out, ds):
    """Decision 12 Dec 02:57: never read a measured frontier below its slowest run. The B300 R1 frontier's slowest run is at
    26.0 tok/s, so at 20 interp_frontier clamps (R1 reference = the 26 tok/s run's throughput, factor 1.374 read as measured(26)
    / model(20)). Strict arm: factor = measured / model at the slowest run (1.486), applied to the model at 20; R1 reference =
    max(model(20) x that, the clamp). Every 20 tok/s reference is rescaled by f_strict / f_clamp."""
    import calibrate_gpu as C
    import run_exp03 as RX
    C.set_lengths("measured")
    RX.measured_frontier.__dict__.pop("pts", None)
    P0 = fitted_params()
    u0 = RX.measured_frontier("deepseek_v3", "fp4")[0][0]
    g0 = RX.gpu_side("deepseek_v3", "fp4", u0, P0)
    g20 = RX.gpu_side("deepseek_v3", "fp4", 20, P0)
    fs = g0["model_correction"]
    sc = fs / out["refs"]["f_r1_20"]
    out["refs"]["strict20"] = dict(slowest_run_tok_s_user=u0, f_strict=fs, scale=sc,
                                   r1_ref=max(g20["gpu_model_tok_s"] * fs, g20["gpu_measured_tok_s"]))
    cache = json.loads(E.CACHE.read_text())
    spec = json.loads(E.SPEC_CACHE.read_text())
    c2, s2 = D / "gpu_ref_v2_strict20.json", D / "gpu_ref_spec_strict20.json"
    cache["deepseek_v3|fp4|20|mid"] = dict(cache["deepseek_v3|fp4|20|mid"], tok_s=out["refs"]["strict20"]["r1_ref"])
    k = "deepseek_v32|fp4|20|mid|131072"
    cache[k] = dict(cache[k], tok_s=cache[k]["tok_s"] * sc)
    for m, al in ALPHA.items():
        k = E.spec_key(m, "fp8", 20, 8192, 1024, al)
        spec[k] = dict(spec[k], tok_s=spec[k]["tok_s"] * sc)
    c2.write_text(json.dumps(cache, indent=1))
    s2.write_text(json.dumps(spec, indent=1))
    keep = E.CACHE, E.SPEC_CACHE
    E.CACHE, E.SPEC_CACHE = c2, s2
    F_R1_35 = json.loads((R / "EXP52/refs.json").read_text())["f_r1_35"]
    F_Q = json.loads((R / "EXP57/applied.json").read_text())["f_primary"]
    orig = E.spec_reference
    try:
        for name, d in ds.items():
            row = out["designs"][name]
            cases = [(m, p, 20) if isl == 8192 else (m, p, 20, isl) for m, p, isl in WORKLOADS]
            r = E.score(d, cases)
            fav = {k: v for k, v in r.items() if k == "combined_score" or k.startswith("ratio_")}

            def central(model, prec, uu, scen, isl, alpha):
                g = dict(orig(model, prec, uu, scen, isl, alpha))
                if model == "qwen3_235b":
                    g["tok_s"] *= F_Q / F_R1_35
                if model == "llama31_70b":
                    g["tok_s"] = out["refs"]["llama_ctrt_20"]
                return g
            E.spec_reference = central
            rc = E.score(d, cases)
            E.spec_reference = orig
            cen = {k: v for k, v in rc.items() if k == "combined_score" or k.startswith("ratio_")}
            row["u20_strict"] = dict(gpu_favourable=fav, central=cen)
            print(name, "u20_strict", fav, "| central", cen.get("combined_score"), flush=True)
    finally:
        E.CACHE, E.SPEC_CACHE = keep
        E.spec_reference = orig
    OUT.write_text(json.dumps(out, indent=1))


def main():
    D.mkdir(parents=True, exist_ok=True)
    for src, dst in ((E.CACHE, D / "gpu_ref_v2_copy.json"), (E.SPEC_CACHE, D / "gpu_ref_spec_copy.json")):
        if not dst.exists():
            shutil.copy(src, dst)
    E.CACHE, E.SPEC_CACHE = D / "gpu_ref_v2_copy.json", D / "gpu_ref_spec_copy.json"
    E.enable_spec()
    out = json.loads(OUT.read_text()) if OUT.exists() else dict(method=__doc__)
    ds = designs()
    build_refs(out)
    OUT.write_text(json.dumps(out, indent=1))
    score_speeds(out, ds)
    floors(out, ds)
    strict20(out, ds)
    OUT.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
