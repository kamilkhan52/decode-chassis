"""EXP74 review readings (fresh Opus review 15 Dec, findings 1, 2, 4, 8): rescale part A's per-workload ratios to
(a) a monotone GPU-favourable reference: ref_env(u) = max over speeds u' >= u of ref(u') (a B300 that serves u' serves u);
(b) R1's measured / model factor interpolated between the measured B300 runs (26.0, 42.5, 95.2 tok/s) instead of the straight line
    across the frontier gap; at 75 tok/s this replaces 1.634 by the interpolated factor for every reference (R1 = model x factor);
(c) both.
Each ratio is exactly inverse in its reference (search/evaluator._ratio: chassis per $ / (B300 tok/s / B300 $)), so the stored
ratio x old ref / new ref is the rescored ratio. Also estimates R1 whole-request rows for the EXP69 leaders (finding 4).
Run: python3 -B tools/exp74_readings.py      Output: results/EXP74/readings.json
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402

D = ROOT / "results/EXP74"
SPEEDS = (20, 35, 50, 75)
WL = [("deepseek_v3", "deepseek_v3|fp4|{u}|mid"), ("qwen3_235b", "qwen3_235b|fp8|{u}|8192|1024|a0.6"),
      ("llama31_70b", "llama31_70b|fp8|{u}|8192|1024|a0.708"), ("deepseek_v32", "deepseek_v32|fp4|{u}|mid|131072")]


def refs_table():
    import calibrate_gpu as C
    import run_exp03 as RX
    from model.gpu_baseline import fitted_params
    C.set_lengths("measured")
    RX.measured_frontier.__dict__.pop("pts", None)
    P0 = fitted_params()
    v2 = json.loads((D / "gpu_ref_v2_copy.json").read_text())
    v2s = json.loads((D / "gpu_ref_v2_strict20.json").read_text())
    sp = json.loads((D / "gpu_ref_spec_copy.json").read_text())
    sps = json.loads((D / "gpu_ref_spec_strict20.json").read_text())
    ref = {}
    for m, k in WL:
        for u in SPEEDS:
            src = (v2s if u == 20 else v2) if m.startswith("deepseek") else (sps if u == 20 else sp)
            ref[(m, u)] = src[k.format(u=u)]["tok_s"]
    # measured runs and the factor at each
    front = RX.measured_frontier("deepseek_v3", "fp4")
    runs = []
    for uu, g in front:
        mt = RX.gpu_side("deepseek_v3", "fp4", uu, P0)["gpu_model_tok_s"]
        runs.append((uu, g / mt if mt else None, mt))
    f_line = {u: RX.gpu_side("deepseek_v3", "fp4", u, P0)["model_correction"] for u in SPEEDS}
    model_r1 = {u: RX.gpu_side("deepseek_v3", "fp4", u, P0)["gpu_model_tok_s"] for u in SPEEDS}

    def f_interp(u):
        pts = [(a, f) for a, f, _ in runs if f]
        for (u0, f0), (u1, f1) in zip(pts, pts[1:]):
            if u0 <= u <= u1:
                return f0 + (u - u0) / (u1 - u0) * (f1 - f0)
        return pts[0][1] if u < pts[0][0] else None
    return ref, runs, f_line, model_r1, f_interp


def main():
    sp = json.loads((D / "speed.json").read_text())
    ref, runs, f_line, model_r1, f_interp = refs_table()
    fi75 = f_interp(75)
    f75 = f_line[75]
    # (b): at 75 every reference scales by fi75 / f75; R1 = max(model x fi75, ...) -> model x fi75 (no measured run at 75)
    ref_b = dict(ref)
    for m, _ in WL:
        ref_b[(m, 75)] = model_r1[75] * fi75 if m == "deepseek_v3" else ref[(m, 75)] * fi75 / f75
    out = dict(method=__doc__, measured_runs=[dict(u=a, factor=f, model_tok_s=mt) for a, f, mt in runs],
               f_straight_line=f_line, f_interp_75=fi75,
               refs={"plain": {f"{m}|{u}": ref[(m, u)] for m, _ in WL for u in SPEEDS},
                     "interp75": {f"{m}|{u}": ref_b[(m, u)] for m, _ in WL for u in SPEEDS}}, designs={})

    def env(R):
        return {(m, u): max(R[(m, v)] for v in SPEEDS if v >= u) for m, _ in WL for u in SPEEDS}
    readings = {"plain": ref, "monotone": env(ref), "interp75": ref_b, "interp75_monotone": env(ref_b)}
    out["refs"]["monotone"] = {f"{m}|{u}": v for (m, u), v in readings["monotone"].items()}
    out["refs"]["interp75_monotone"] = {f"{m}|{u}": v for (m, u), v in readings["interp75_monotone"].items()}
    # Central basis (number check 16 Dec 00:10): its Llama reference is EXP52's C_trt, which carries no borrowed factor, so its
    # envelope is over C_trt itself (highest at 35) and the interpolated-factor reading does not touch it.
    ct = {u: sp["refs"][f"llama_ctrt_{u}"] for u in SPEEDS}
    refc, refc_b = dict(ref), dict(ref_b)
    for u in SPEEDS:
        refc[("llama31_70b", u)] = refc_b[("llama31_70b", u)] = ct[u]
    readings_c = {"plain": refc, "monotone": env(refc), "interp75": refc_b, "interp75_monotone": env(refc_b)}
    for dn, rows in sp["designs"].items():
        o = out["designs"][dn] = {}
        for u in SPEEDS:
            ck = "u20_strict" if u == 20 else f"u{u}"
            for basis in ("gpu_favourable", "central"):
                r = rows[ck][basis]
                base, RD = (ref, readings) if basis == "gpu_favourable" else (refc, readings_c)
                for rd, R in RD.items():
                    rat = {}
                    for m, _ in WL:
                        key = f"ratio_{m}_{u}" + ("_128k" if m == "deepseek_v32" else "")
                        rat[m] = r[key] * base[(m, u)] / R[(m, u)]
                    gm = math.exp(sum(math.log(v) for v in rat.values()) / len(rat))
                    o[f"u{u}|{basis}|{rd}"] = dict(score=gm, **rat)
    # Finding 4: R1 whole request for the EXP69 leaders, estimated by scaling the HBM3E seed's replayed R1 ratio by steady ratios
    wr = json.loads((D / "whole_request.json").read_text())["cases"]["r1_mooncake"]
    seed = wr["designs"]["hbm3e"]["decode_only"]
    s_seed = sp["designs"]["seed_hbm3e"]["u35"]["gpu_favourable"]["ratio_deepseek_v3_35"]
    est = {}
    for dn in ("hbm3e_mesh8_330", "hbm3e_torus9_330"):
        r = seed * sp["designs"][dn]["u35"]["gpu_favourable"]["ratio_deepseek_v3_35"] / s_seed
        est[dn] = dict(decode_only_estimate=r, **{f"whole_{k}": (1 + wr[f"x_{k}"]) / (1 / r + wr[f"x_{k}"])
                                                   for k in ("low_eff", "high_eff")})
    out["r1_whole_leaders_estimate"] = est
    (D / "readings.json").write_text(json.dumps(out, indent=1))
    print("runs", [(round(a, 1), round(f, 3) if f else None) for a, f, _ in runs], "f_interp_75", round(fi75, 3))
    for dn, o in out["designs"].items():
        print(dn, " ".join(f"{u}:" + "/".join(f"{o[f'u{u}|gpu_favourable|{rd}']['score']:.3f}" for rd in readings)
                           for u in SPEEDS))
    print("central:")
    for dn, o in out["designs"].items():
        print(dn, " ".join(f"{u}:" + "/".join(f"{o[f'u{u}|central|{rd}']['score']:.3f}" for rd in readings)
                           for u in SPEEDS))
    print("R1 whole est", {k: {a: round(b, 3) for a, b in v.items()} for k, v in est.items()})


if __name__ == "__main__":
    main()
