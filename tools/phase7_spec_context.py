"""Phase 7 on the speculation basis: context sensitivity (steady model, 35 tok/s per user, 1k out, input 2k-128k) with
speculative decoding (EAGLE-style head on the MTP draft path) on both sides, for the three replayed designs (EXP44 seeds,
evaluator v5.7, serving term off: the basis of results/PHASE7/speed_context.json, which had no drafts).

Qwen3-235B (EXP53 amendment A rule, extended to other contexts): B300 reference = max(step model with drafts x R1's measured
÷ model factor at 35, the reference without drafts), alpha 0.5 / 0.6 / 0.7 (0.6 fitted); gives the GPU-favourable end
("R1-factor bound"); the primary Qwen-family reading = that x EXP57's multiplier (1.546 / f_Q same-layout) [model].
Llama-3.1-70B (EXP52 central rule): B300 = Llama-calibrated model (TRT refit) with drafts, chassis at overhead parity;
alpha 0.6 / 0.708 / 0.8. Bound with drafts by EXP63's rule: central_spec x bound_nospec / central_nospec, where bound_nospec
is the steady ratio against EXP52's GPU-favourable reference max(A, B_trt), i.e. max(R1-fitted model, Llama TRT-refit model)
x R1's factor; taken as speed_context.json's value (reference A) x A / max(A, B_trt) (review 2026-12-12 finding 1; the first
run used A alone, 6-17 % chassis-favourable; kept as bound_nospec_refA / bound_spec_refA) [model].
DeepSeek-R1 already had MTP on both sides at every context (results/PHASE7/sensitivity.json, R1 128k).
Run: python3 -B tools/phase7_spec_context.py      Output: results/PHASE7/spec_context.json (rerun skips finished cells)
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

R = ROOT / "results"
OUT = R / "PHASE7/spec_context.json"
TMP = R / "PHASE7/spec_context_caches"
FAMS = ("hbm4", "hbm3e", "gddr7_fanout")
CONTEXTS = (2048, 8192, 32768, 65536, 131072)
U, OSL = 35, 1024
OLD = json.loads((R / "PHASE7/speed_context_gpu_cache.json").read_text())
SC = json.loads((R / "PHASE7/speed_context.json").read_text())


def key(model, isl):
    return f"{model}|fp8|{U}|mid" + ("" if isl == E.ISL else f"|{isl}")


def steady(d, model, isl, cache_path, P=None, tau_us=None):
    base_fp, base_set, base_cache = MC.fitted_params, E.SETTING, E.CACHE
    if P is not None:
        MC.fitted_params = lambda: P
    if tau_us is not None:
        E.SETTING = ("mid", tau_us, 1.0, 0.62)
    E.CACHE = cache_path
    E.OSL, E.SERVING_TERM = OSL, False
    try:
        r = E.score(d, [(model, "fp8", U, isl)] if isl != E.ISL else [(model, "fp8", U)])
    finally:
        E.OSL, E.SERVING_TERM = 1024, True
        MC.fitted_params, E.SETTING, E.CACHE = base_fp, base_set, base_cache
    k = [x for x in r if x.startswith(f"ratio_{model}_{U}")]
    return r[k[0]] if k else None


def gpu(model, isl, P, mtp):
    s = set(GB.MTP_MODELS)
    GB.MTP_MODELS = s | {model} if mtp else s - {model}
    try:
        m = best_at_target("b300", model, "fp8", isl + OSL / 2, isl + OSL, 1 / U, P, mtp=mtp)
    finally:
        GB.MTP_MODELS = s
    return 8 * m["tok_s_gpu"], f"tp{m['tp']} ep{m['ep']} d={m['draft']} B={m['batch']:.0f}"


def with_mtp(model, on, fn):
    s = set(GB.MTP_MODELS)
    GB.MTP_MODELS = s | {model} if on else s - {model}
    try:
        return fn()
    finally:
        GB.MTP_MODELS = s


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    out = json.loads(OUT.read_text()) if OUT.exists() else dict(method=__doc__, qwen3={}, llama={}, refs={})
    P0 = fitted_params()
    f_r1 = json.loads((R / "EXP52/refs.json").read_text())[f"f_r1_{U}"]
    mult = json.loads((R / "EXP57/applied.json").read_text())["multiplier"]
    fj = json.loads((R / "EXP52/fit.json").read_text())
    out["f_r1"], out["qwen_multiplier"] = f_r1, mult
    designs = {f: E.validate(json.loads((R / f"EXP45/armC_{f}.json").read_text())["design"]) for f in FAMS}

    # Qwen3-235B
    base = TMP / "qwen3_nospec.json"
    base.write_text(json.dumps(OLD, indent=1))
    for al in (0.5, 0.6, 0.7):
        P = replace(P0, mtp_alpha=al)
        cache = dict(OLD)
        for c in CONTEXTS:
            k = key("qwen3_235b", c)
            t, lay = gpu("qwen3_235b", c, P, True)
            cache[k] = dict(OLD[k], tok_s=max(t * f_r1, OLD[k]["tok_s"]))
            out["refs"][f"qwen3|a{al}|{c}"] = dict(spec=t * f_r1, nospec=OLD[k]["tok_s"], gain=t * f_r1 / OLD[k]["tok_s"], layout=lay)
        cp = TMP / f"qwen3_a{al}.json"
        cp.write_text(json.dumps(cache, indent=1))
        for fam, d in designs.items():
            for c in CONTEXTS:
                ck = f"{fam}|a{al}|ctx{c // 1024}k"
                if ck in out["qwen3"]:
                    continue
                s0 = with_mtp("qwen3_235b", False, lambda: steady(d, "qwen3_235b", c, base, P0))
                s1 = with_mtp("qwen3_235b", True, lambda: steady(d, "qwen3_235b", c, cp, P))
                old = SC[fam]["qwen3"][f"ctx{c // 1024}k|u35"]["steady"]
                out["qwen3"][ck] = dict(nospec=s0, nospec_speed_context=old, bound_spec=s1, primary_spec=s1 * mult,
                                        change=s1 / s0 - 1)
                OUT.write_text(json.dumps(out, indent=1))
                print("qwen3", ck, round(s0, 3), "(sc", old, ")", "->", round(s1, 3), "primary", round(s1 * mult, 3), flush=True)

    # Llama-3.1-70B, central rule (EXP52) and EXP63 bound
    tau = fj["refit_trt"]["tau_layer"] * 1e6
    Pt0 = replace(P0, tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"])
    c0 = dict(OLD)
    for c in CONTEXTS:
        k = key("llama31_70b", c)
        t, lay = gpu("llama31_70b", c, Pt0, False)
        c0[k] = dict(OLD[k], tok_s=t)
        out["refs"][f"llama|central_nospec|{c}"] = dict(tok_s=t, old_bound_ref=OLD[k]["tok_s"], layout=lay)
    p0 = TMP / "llama_central_nospec.json"
    p0.write_text(json.dumps(c0, indent=1))
    for al in (0.6, 0.708, 0.8):
        Pt = replace(Pt0, mtp_alpha=al)
        c1 = dict(OLD)
        for c in CONTEXTS:
            k = key("llama31_70b", c)
            t, lay = gpu("llama31_70b", c, Pt, True)
            c1[k] = dict(OLD[k], tok_s=t)
            out["refs"][f"llama|central_spec|a{al}|{c}"] = dict(tok_s=t, layout=lay)
        p1 = TMP / f"llama_central_spec_a{al}.json"
        p1.write_text(json.dumps(c1, indent=1))
        for fam, d in designs.items():
            for c in CONTEXTS:
                ck = f"{fam}|a{al}|ctx{c // 1024}k"
                if ck in out["llama"]:
                    continue
                s0 = with_mtp("llama31_70b", False, lambda: steady(d, "llama31_70b", c, p0, replace(Pt, mtp_alpha=P0.mtp_alpha), tau))
                s1 = with_mtp("llama31_70b", True, lambda: steady(d, "llama31_70b", c, p1, Pt, tau))
                bn = SC[fam]["llama"][f"ctx{c // 1024}k|u35"]["steady"]
                out["llama"][ck] = dict(central_nospec=s0, central_spec=s1, bound_nospec=bn,
                                        bound_spec=(s1 * bn / s0 if s0 and s1 else None))
                OUT.write_text(json.dumps(out, indent=1))
                print("llama", ck, round(s0, 3), "->", round(s1, 3), "bound", bn, "->",
                      round(s1 * bn / s0, 3) if s0 and s1 else None, flush=True)
    fix_bound(out, f_r1)
    OUT.write_text(json.dumps(out, indent=1))


def fix_bound(out, f_r1):
    """Review finding 1: EXP52/EXP63's GPU-favourable reference is max(A, B, B_trt) x f_r1 (B_trt at every cell there);
    speed_context.json used A alone. Rescale bound_nospec by A / max(A, B_trt) (ratio is inverse in the reference)."""
    for ck, v in out["llama"].items():
        fam, al, ctx = ck.split("|")
        c = int(ctx[3:-1]) * 1024
        A = out["refs"][f"llama|central_nospec|{c}"]["old_bound_ref"]
        Bt = out["refs"][f"llama|central_nospec|{c}"]["tok_s"] * f_r1
        v.setdefault("bound_nospec_refA", v["bound_nospec"])
        v.setdefault("bound_spec_refA", v["bound_spec"])
        v["bound_ref_scale"] = A / max(A, Bt)
        v["bound_nospec"] = v["bound_nospec_refA"] * v["bound_ref_scale"]
        v["bound_spec"] = v["central_spec"] * v["bound_nospec"] / v["central_nospec"]


if __name__ == "__main__":
    main()
