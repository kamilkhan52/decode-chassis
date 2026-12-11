"""EXP42: decompose the gap in tokens/s per TB/s of memory bandwidth between the GDDR7 chassis leader and HGX B300.

Five chassis-model terms swapped to B300's values in all 32 combinations (A compute per byte, B fabric per byte,
C memory efficiency, D serving term off, E 8 large chips instead of 32), Shapley values on log(tokens per TB/s);
F = B300's measured / model factor (evaluation asymmetry). Closure: all five swapped vs B300's own model.
Output: results/EXP42/analysis.json
"""
from __future__ import annotations

import copy
import itertools
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP42"
TERMS = "ABCDE"
NAMES = {"A": "compute per byte", "B": "fabric bandwidth per byte", "C": "memory efficiency",
         "D": "busiest-group serving charge", "E": "8 large chips instead of 32", "F": "GPU measured / model"}


def setup():
    from search import evaluator as E
    from model.gpu_step import HW
    E.SWITCH_TRAY_RULE = True
    E.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
    a = json.loads((ROOT / "results" / "EXP41" / "analysis.json").read_text())
    d = copy.deepcopy(a["chassis"]["gddr7_switch"]["design"])
    b, I = E.build_design(E.validate(d))
    return E, HW["b300"], b, I


def variant(E, g, b0, I, on: frozenset):
    from model.chassis import chassis_params
    b = copy.deepcopy(b0)
    dev = dict(b["device"])
    if "A" in on:
        for k, ratio in (("fp8", g["fp8"] / g["bw"]), ("fp4", g["fp4"] / g["bw"]), ("bf16", g["bf16"] / g["bw"])):
            dev[k] = max(dev[k], ratio * dev["bw"])
    if "B" in on:
        dev["link"] = max(dev["link"], g["link"] / g["bw"] * dev["bw"])
        dev["scaleout"] = dev["link"]
    if "E" in on:
        k = b["design"].chips // 8
        for f in ("bw", "cap", "fp4", "fp8", "bf16", "link", "scaleout"):
            dev[f] = dev[f] * k
        dev["nvl_domain"] = 8
        b["design"] = replace(b["design"], chips=8)
    b["device"] = dev
    scen, tau, cf, em = E.SETTING
    P = chassis_params(scen, tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
    if "C" in on:
        from model.gpu_baseline import fitted_params
        P = replace(P, eta_mem=fitted_params().eta_mem)
    return b, P


def tok_per_tbs(E, g, b0, I, on, case):
    from model.chassis import evaluate
    from model.gpu_baseline import drafts_for
    model, prec, u, isl = E._case(case)
    b, P = variant(E, g, b0, I, on)
    if "D" not in on and isl <= E.TERM_MAX_ISL:
        P = E.serving_params(P)
    ev = evaluate(b, model, prec, isl, E.OSL, 1 / u, P, drafts=drafts_for(model, True))
    if not ev:
        return 0.0, None
    return ev["tok_s"] / b0["bw_total_tbs"], {k: ev[k] for k in ("batch", "draft", "ep", "width", "attn_tp", "dpattn")
                                              if k in ev} | {"ms": {k: round(v, 3) for k, v in ev["ms"].items()}}


def shapley(vals: dict) -> dict:
    n = len(TERMS)
    phi = {}
    for t in TERMS:
        s = 0.0
        for r in range(n):
            for S in itertools.combinations([x for x in TERMS if x != t], r):
                w = math.factorial(r) * math.factorial(n - r - 1) / math.factorial(n)
                s += w * (math.log(vals[frozenset(S) | {t}]) - math.log(vals[frozenset(S)]))
        phi[t] = s
    return phi


def main():
    from model.gpu_baseline import best_at_target, fitted_params
    OUT.mkdir(parents=True, exist_ok=True)
    E, g, b0, I = setup()
    out = {"chassis_bw_tbs": b0["bw_total_tbs"], "b300_bw_tbs": 8 * g["bw"] / 1e12, "cases": {}}
    for case in E.SEARCH:
        model, prec, u, isl = E._case(case)
        key = E._case_key(model, u, isl)
        vals, detail = {}, {}
        for r in range(len(TERMS) + 1):
            for S in itertools.combinations(TERMS, r):
                v, ev = tok_per_tbs(E, g, b0, I, frozenset(S), case)
                vals[frozenset(S)], detail["".join(S) or "-"] = v, dict(tok_per_tbs=round(v, 2), ev=ev)
        m = best_at_target("b300", model, prec, isl + E.OSL / 2, isl + E.OSL, 1 / u, fitted_params(), mtp=True)
        b300_model = 8 * m["tok_s_gpu"] / (8 * g["bw"] / 1e12)
        ref = E.gpu_reference(model, prec, u, "mid", isl)
        b300_ref = ref["tok_s"] / (8 * g["bw"] / 1e12)
        base, full = vals[frozenset()], vals[frozenset(TERMS)]
        phi = shapley(vals)
        F = math.log(b300_ref / b300_model)
        resid = math.log(b300_model / full)
        gap = math.log(b300_ref / base)
        shares = {t: round(phi[t] / gap, 4) for t in TERMS} | {"F": round(F / gap, 4), "residual": round(resid / gap, 4)}
        out["cases"][key] = dict(
            chassis_tok_per_tbs=round(base, 2), all_swapped_tok_per_tbs=round(full, 2),
            b300_model_tok_per_tbs=round(b300_model, 2), b300_reference_tok_per_tbs=round(b300_ref, 2),
            b300_model_layout=dict(tp=m["tp"], ep=m["ep"], dpattn=m["dpattn"], batch=round(m["batch"], 1), draft=m["draft"],
                                   ms={k: round(v, 3) for k, v in m["ms"].items()}),
            gap_factor=round(b300_ref / base, 3), closure_ratio=round(full / b300_model, 4),
            closure_pass=abs(full / b300_model - 1) <= 0.10,
            shapley_log={t: round(v, 4) for t, v in phi.items()}, F_log=round(F, 4), residual_log=round(resid, 4),
            shares=shares, factor={t: round(math.exp(phi[t]), 3) for t in TERMS} | {"F": round(math.exp(F), 3),
                                                                                     "residual": round(math.exp(resid), 3)},
            single_swaps={t: round(vals[frozenset(t)] / base, 3) for t in TERMS}, combos=detail)
        c = out["cases"][key]
        print(key, "chassis", c["chassis_tok_per_tbs"], "all-swapped", c["all_swapped_tok_per_tbs"], "B300 model",
              c["b300_model_tok_per_tbs"], "ref", c["b300_reference_tok_per_tbs"], "closure", c["closure_ratio"],
              "factors", c["factor"], flush=True)
    # Follow-up (preregistered): price the material chassis-side swaps on evaluator v5.5
    d0 = json.loads((ROOT / "results" / "EXP41" / "analysis.json").read_text())["chassis"]["gddr7_switch"]["design"]

    def sc(prov=True, **kw):
        d = copy.deepcopy(d0)
        d.update(kw)
        r = E.score(E.validate(d), provisioning=prov)
        return {k: r.get(k) for k in ("combined_score", "error", "power_kw", "power_kw_provisioned", "price_usd")} | \
            {k: v for k, v in r.items() if k.startswith("ratio_")}
    out["pricing"] = {
        "base": sc(),
        "compute_per_byte": {str(f): sc(flop_per_byte=f) for f in (400, 500, 562.5)},
        "compute_per_byte_uncapped_power": {str(f): sc(False, flop_per_byte=f) for f in (323, 400, 500, 562.5)},
        "fewer_larger_chips": {f"{c}x{u}": sc(chips=c, units_per_chip=u) for c, u in ((16, 32), (8, 64), (16, 16), (24, 16))},
        "more_lanes": {str(n): sc(serdes_lanes=n) for n in (16, 24)}}
    # Crediting the chassis with B300's measured / model factor (the asymmetry F) on the EXP41 numbers
    a41 = json.loads((ROOT / "results" / "EXP41" / "analysis.json").read_text())
    Fx = out["cases"]["deepseek_v3_35"]["factor"]["F"]
    out["credited_F"] = {n: dict(F=Fx, vs_b300=round(E_hook * Fx, 4), vs_nvl72=round(r["vs_nvl72_per_4yr_usd"]["mid_typical"]["search_gm"] * Fx, 4))
                         for n, r in a41["chassis"].items() for E_hook in [a41["inputs"]["hook"][n]]}
    print("pricing", json.dumps(out["pricing"]["compute_per_byte_uncapped_power"]), "credited", out["credited_F"])
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
