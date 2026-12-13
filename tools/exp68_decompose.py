"""EXP68: decompose the gap in tokens/s per TB/s between the final HBM designs (EXP44 seeds, evaluator v5.7) and HGX B300, on the
speculation basis (experiments/EXP68_hbm_design_gap_decomposition.md).

Six chassis-model terms swapped to B300's values in all 64 combinations (A compute per byte, B fabric per byte, C memory
efficiency, D busiest-group serving charge off, E 8 chips instead of 9, G capacity per TB/s), Shapley values on log(tokens per
TB/s); F = B300's measured / model factor (evaluation asymmetry). Closure: all six swapped vs B300's own model with the same drafts.
Output: results/EXP68/analysis.json   Run: python3 -B tools/exp68_decompose.py
"""
from __future__ import annotations

import copy
import importlib.util
import itertools
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP68"
TERMS = "ABCDEG"
NAMES = {"A": "compute per byte", "B": "fabric bandwidth per byte", "C": "memory efficiency",
         "D": "busiest-group serving charge", "E": "8 chips on a switch instead of 9 on a torus", "G": "memory capacity per TB/s",
         "F": "GPU measured / model"}
# (key, model, precision, isl, osl, tok/s per user, alpha or None for the evaluator default, measured/model factors)
CASES = [("qwen3_coding", "qwen3_235b", "fp8", 5836, 796, 35, 0.6, {"r1_end": 1.546, "qwen_end": 1.3256}),
         ("qwen3_chat", "qwen3_235b", "fp8", 2151, 416, 35, 0.6, {"r1_end": 1.546, "qwen_end": 1.3256}),
         ("r1", "deepseek_v3", "fp4", 8192, 1024, 35, None, {"measured": 1.546})]


def seed(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "search" / "seeds" / "v57" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.design()


def variant(E, g, b0, I, on: frozenset):
    from model.chassis import chassis_params
    b = copy.deepcopy(b0)
    dev = dict(b["device"])
    if "A" in on:
        for k in ("fp8", "fp4", "bf16"):
            dev[k] = max(dev[k], g[k] / g["bw"] * dev["bw"])
    if "B" in on:
        dev["link"] = max(dev["link"], g["link"] / g["bw"] * dev["bw"])
        dev["scaleout"] = max(dev.get("scaleout", 0), dev["link"])
    if "G" in on:
        dev["cap"] = max(dev["cap"], g["cap"] / g["bw"] * dev["bw"])
    if "E" in on:
        k = b["design"].chips / 8
        for f in ("bw", "cap", "fp4", "fp8", "bf16", "link", "scaleout"):
            if f in dev:
                dev[f] = dev[f] * k
        dev["nvl_domain"] = 8
        dev.pop("fabric", None)       # 8 chips on a switch, as the B300 (and EXP42's E); bundles chip count and topology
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
    _, model, prec, isl, osl, u, _, _ = case
    b, P = variant(E, g, b0, I, on)
    if "D" not in on and isl <= E.TERM_MAX_ISL:
        P = E.serving_params(P)
    ev = evaluate(b, model, prec, isl, osl, 1 / u, P, drafts=drafts_for(model, True))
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
    import model.chassis as MC
    import model.gpu_baseline as GB
    from model.gpu_baseline import best_at_target, fitted_params
    from model.gpu_step import HW
    from search import evaluator as E
    OUT.mkdir(parents=True, exist_ok=True)
    g = HW["b300"]
    P0 = fitted_params()
    out = {"b300_bw_tbs": 8 * g["bw"] / 1e12, "b300_gb_per_tbs": g["cap"] / g["bw"] * 1e3, "designs": {}}
    base_fp = MC.fitted_params
    for name, fam in (("a_hbm3e", "hbm3e"), ("b_hbm4", "hbm4")):
        b0, I = E.build_design(E.validate(seed(name)))
        fo = {"bw_tbs": round(b0["bw_total_tbs"], 2), "cases": {}}
        for case in CASES:
            key, model, prec, isl, osl, u, alpha, factors = case
            P = replace(P0, mtp_alpha=alpha) if alpha is not None else P0
            mtp0 = set(GB.MTP_MODELS)
            if alpha is not None:
                GB.MTP_MODELS = mtp0 | {model}
            MC.fitted_params = (lambda P=P: P)
            try:
                vals, detail = {}, {}
                for r in range(len(TERMS) + 1):
                    for S in itertools.combinations(TERMS, r):
                        v, ev = tok_per_tbs(E, g, b0, I, frozenset(S), case)
                        vals[frozenset(S)], detail["".join(S) or "-"] = v, dict(tok_per_tbs=round(v, 2), ev=ev)
                m = best_at_target("b300", model, prec, isl + osl / 2, isl + osl, 1 / u, P, mtp=True)
            finally:
                MC.fitted_params = base_fp
                GB.MTP_MODELS = mtp0
            b300_model = 8 * m["tok_s_gpu"] / (8 * g["bw"] / 1e12)
            base, full = vals[frozenset()], vals[frozenset(TERMS)]
            phi = shapley(vals)
            resid = math.log(b300_model / full)
            rows = {}
            for fk, fv in factors.items():
                b300_ref = b300_model * fv
                gap = math.log(b300_ref / base)
                F = math.log(fv)
                rows[fk] = dict(b300_reference_tok_per_tbs=round(b300_ref, 2), gap_factor=round(b300_ref / base, 3),
                                shares={t: round(phi[t] / gap, 4) for t in TERMS} | {"F": round(F / gap, 4),
                                                                                    "residual": round(resid / gap, 4)})
            fo["cases"][key] = dict(
                chassis_tok_per_tbs=round(base, 2), all_swapped_tok_per_tbs=round(full, 2),
                b300_model_tok_per_tbs=round(b300_model, 2),
                b300_model_layout=dict(tp=m["tp"], ep=m["ep"], dpattn=m["dpattn"], batch=round(m["batch"], 1),
                                       draft=m["draft"], ms={k: round(v, 3) for k, v in m["ms"].items()}),
                closure_ratio=round(full / b300_model, 4), closure_pass=abs(full / b300_model - 1) <= 0.10,
                shapley_log={t: round(v, 4) for t, v in phi.items()}, residual_log=round(resid, 4),
                factor={t: round(math.exp(phi[t]), 3) for t in TERMS} | {"residual": round(math.exp(resid), 3)},
                by_reference=rows, single_swaps={t: round(vals[frozenset(t)] / base, 3) for t in TERMS}, combos=detail)
            c = fo["cases"][key]
            print(fam, key, "chassis", c["chassis_tok_per_tbs"], "all", c["all_swapped_tok_per_tbs"], "B300 model",
                  c["b300_model_tok_per_tbs"], "closure", c["closure_ratio"], "factors", c["factor"],
                  "shares", {k: v["shares"] for k, v in rows.items()}, flush=True)
        out["designs"][fam] = fo
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1))
    print("wrote", OUT / "analysis.json")


if __name__ == "__main__":
    main()
