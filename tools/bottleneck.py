"""Bottleneck analysis (13 Dec 2026, deck slides `bottleneck` and `bottleneck_why`): what limits each system's decode
throughput at its operating point, for DeepSeek-R1, Qwen3-235B coding (and chat) and Llama-3.1-70B chat.

Read-only use of the model and evaluator (model/chassis.py, model/gpu_step.py, model/gpu_baseline.py, search/evaluator.py);
nothing in them is changed. Each case is evaluated on the exact basis of the result file behind the deck's headline number,
and the steady per-dollar ratio is asserted against that file before anything is decomposed:

  * DeepSeek-R1 FP4, 8k in / 1k out: evaluator v5.7 reference setting, serving term off, multi-token prediction on both sides
    (alpha 0.708), B300 = the measured InferenceX frontier (= model x 1.546). Steady ratios: results/EXP44/hook/hook.jsonl
    r1_steady_serving_off; real traffic: x best_factor = corrected_r1 (HBM3E 0.66) (tools/g5_hook_watch.py).
  * Qwen3-235B FP8, Bailian coding 5,836 / 796 and chat 2,151 / 416: drafts on both sides at alpha 0.6, B300 = model with
    drafts x R1's factor (results/EXP53/qwen3_cache_a0.6.json), steady_spec in results/EXP53/qwen3_spec.json; real traffic
    = EXP47 applied / steady (results/EXP47/applied.json); the Qwen-family factor end in results/EXP57/applied.json.
  * Llama-3.1-70B FP8, Bailian chat 2,151 / 416: drafts on both sides at alpha 0.708, B300 = Llama-calibrated model
    (TensorRT-LLM refit of per-layer and per-collective times, results/EXP52/fit.json refit_trt, no borrowed factor), chassis at
    the same overheads; results/EXP52/central.json (gain_chassis gives the steady ratio with drafts), EXP63/llama50_spec.json.

Decomposition of one step (model/gpu_step.py adds its kernels): every compute kernel costs max(memory time, compute time), so
  step = weight reads + KV reads + (compute beyond memory, summed over kernels where compute is slower)
         + exchange data + fixed latencies (per layer, per collective, per fabric hop) + draft passes [+ busiest-group charge]
and the time per output token = step / tokens accepted per step. Memory and compute times come from the same step_time call
on the same device with compute (resp. bandwidth) set to infinity; hop latency from the fabric with hop_s = 0. Every sum is
asserted equal to the evaluator's own step and time per token.
Output: results/BOTTLENECK/analysis.json [model; ratios asserted against the files above].
Run: python3 -B tools/bottleneck.py
"""
from __future__ import annotations

import json
import math
import sys
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402
import model.chassis as MC  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
from model.gpu_step import HW, W, max_batch, step_time  # noqa: E402
from model.arch import params as arch_params  # noqa: E402

RES = ROOT / "results"
OUT = RES / "BOTTLENECK"
U = 35
INF = 1e30


def load(p):
    return json.loads((RES / p).read_text())


def close(a, b, tol, what):
    if not (abs(a - b) <= tol * max(1.0, abs(b))):
        raise AssertionError(f"{what}: {a} != {b} (tol {tol})")


# ------------------------------------------------------------------------------------------------ designs (from files)
def designs():
    e43 = load("EXP43/v57_refine.json")
    out = dict(
        gddr7=dict(label="GDDR7 chassis, 32 chips on a switch", src="results/EXP37/analysis.json gddr7.switch.design",
                   d=load("EXP37/analysis.json")["gddr7"]["switch"]["design"]),
        hbm3e=dict(label="HBM3E per chip, 9 chips x 8 stacks", src="results/EXP43/v57_refine.json hbm3e.best",
                   d=e43["hbm3e"]["best"]["design"]),
        hbm4=dict(label="HBM4 per chip, 9 chips x 7 stacks", src="results/EXP43/v57_refine.json hbm4.best",
                  d=e43["hbm4"]["best"]["design"]),
        hbm4_9x6=dict(label="HBM4 per chip, 9 chips x 6 stacks (Qwen3 redesign)",
                      src="results/EXP54/partB.json q1_hbm4_9x6_175_torus", d=load("EXP54/partB.json")["q1_hbm4_9x6_175_torus"]["design"]),
    )
    # the HBM designs behind the headline Qwen3 / Llama numbers are the EXP45 arm C designs: same as EXP43's best
    for k in ("hbm3e", "hbm4"):
        a = load(f"EXP45/armC_{k}.json")["design"]
        assert {**a, "capacity_gb_per_unit": float(a["capacity_gb_per_unit"])} == \
            {**out[k]["d"], "capacity_gb_per_unit": float(out[k]["d"]["capacity_gb_per_unit"])}, k
    for v in out.values():
        v["d"] = E.validate(json.loads(json.dumps(v["d"])))
    return out


# ------------------------------------------------------------------------------------------------ case contexts
@contextmanager
def basis(case):
    """Patch the evaluator exactly as the tool behind each headline did (restored on exit)."""
    keep = (MC.fitted_params, E.SETTING, E.CACHE, E.OSL, E.SERVING_TERM, set(GB.MTP_MODELS))
    try:
        E.SERVING_TERM = False
        E.OSL = case["osl"]
        if case.get("P_chassis") is not None:
            MC.fitted_params = (lambda P=case["P_chassis"]: P)
        if case.get("tau_us") is not None:
            E.SETTING = ("mid", case["tau_us"], 1.0, 0.62)
        if case.get("cache") is not None:
            E.CACHE = case["cache"]
        if case.get("spec_model"):
            GB.MTP_MODELS = set(GB.MTP_MODELS) | {case["model"]}
        yield
    finally:
        MC.fitted_params, E.SETTING, E.CACHE, E.OSL, E.SERVING_TERM, mtp = keep
        GB.MTP_MODELS = mtp


def cases():
    P0 = GB.fitted_params()
    fj = load("EXP52/fit.json")["refit_trt"]
    Pq = replace(P0, mtp_alpha=0.6)
    Pt = replace(P0, tau_layer=fj["tau_layer"], tau_coll=fj["tau_coll"], mtp_alpha=0.708)
    return {
        "r1": dict(title="DeepSeek-R1 FP4, 8k in / 1k out", model="deepseek_v3", prec="fp4", isl=8192, osl=1024,
                   P_chassis=None, tau_us=None, cache=None, spec_model=False, P_gpu=P0, alpha=P0.mtp_alpha),
        "qwen3_coding": dict(title="Qwen3-235B FP8, coding 5,836 in / 796 out", model="qwen3_235b", prec="fp8", isl=5836,
                             osl=796, P_chassis=Pq, tau_us=None, cache=RES / "EXP53" / "qwen3_cache_a0.6.json",
                             spec_model=True, P_gpu=Pq, alpha=0.6, trace="blcoder"),
        "qwen3_chat": dict(title="Qwen3-235B FP8, chat 2,151 in / 416 out", model="qwen3_235b", prec="fp8", isl=2151,
                           osl=416, P_chassis=Pq, tau_us=None, cache=RES / "EXP53" / "qwen3_cache_a0.6.json",
                           spec_model=True, P_gpu=Pq, alpha=0.6, trace="bltraceA"),
        "llama_chat": dict(title="Llama-3.1-70B FP8, chat 2,151 in / 416 out", model="llama31_70b", prec="fp8", isl=2151,
                           osl=416, P_chassis=Pt, tau_us=fj["tau_layer"] * 1e6, cache=RES / "EXP52" / "gpu_cache_central_spec_a0.708.json",
                           spec_model=True, P_gpu=Pt, alpha=0.708, trace="bltraceA"),
    }


# ------------------------------------------------------------------------------------------------ decomposition
def _devs(dev):
    comp_inf = {**dev, "fp8": INF, "bf16": INF, "fp4": INF}
    bw_inf = {k: v for k, v in dev.items() if k != "memory_bw_cap"}
    bw_inf["bw"] = INF
    nohop = dict(dev)
    if dev.get("fabric") is not None:
        nohop["fabric"] = replace(dev["fabric"], hop_s=0.0)
    return comp_inf, bw_inf, nohop


def decompose(dev, model, prec, tp, ep, dp, a, B, ctx, P, draft, *, pp=1, group=0.0, chassis=True):
    """Step components in ms. tp = group width (chips of one model copy), a = attention width inside it."""
    full = step_time(dev, model, prec, tp, ep, dp, B, ctx, P, attn_tp=a, draft=draft)
    tok = draft + 1
    comp_inf, bw_inf, nohop = _devs(dev)
    main = step_time(dev, model, prec, tp, ep, dp, B, ctx, P, attn_tp=a, _tok=tok)
    mem = step_time(comp_inf, model, prec, tp, ep, dp, B, ctx, P, attn_tp=a, _tok=tok)
    cmp_ = step_time(bw_inf, model, prec, tp, ep, dp, B, ctx, P, attn_tp=a, _tok=tok)
    nh = step_time(nohop, model, prec, tp, ep, dp, B, ctx, P, attn_tp=a, _tok=tok)
    for x in ("t_nonexpert", "t_expert", "t_attn"):
        close(getattr(main, x), max(getattr(mem, x), getattr(cmp_, x)), 1e-9, f"max(mem, compute) {x}")
    m = W["models"][model]
    p = arch_params(m)
    scale = (m["hidden"] / 7168) ** P.tau_hidden_exp
    per_layer = m["layers"] * P.tau_layer * scale
    hop = main.t_comm - nh.t_comm
    hop_pp = (pp - 1) * P.tau_coll if pp > 1 else 0.0
    ms = dict(
        weights=(mem.t_nonexpert + mem.t_expert),
        weights_expert=mem.t_expert, weights_nonexpert=mem.t_nonexpert,
        kv=mem.t_attn,
        compute=sum(max(0.0, getattr(main, x) - getattr(mem, x)) for x in ("t_nonexpert", "t_expert", "t_attn")),
        compute_attn=max(0.0, main.t_attn - mem.t_attn),
        compute_gemm=max(0.0, main.t_nonexpert - mem.t_nonexpert) + max(0.0, main.t_expert - mem.t_expert),
        exchange=nh.t_comm,
        fixed_layer=per_layer,
        fixed_coll=main.t_fixed - per_layer + hop + hop_pp,
        draft=full.t_draft * pp,
        group=group,
    )
    ms["fixed"] = ms["fixed_layer"] + ms["fixed_coll"]
    step = ms["weights"] + ms["kv"] + ms["compute"] + ms["exchange"] + ms["fixed"] + ms["draft"] + ms["group"]
    close(step, full.t_step + group + hop_pp + (pp - 1) * full.t_draft, 1e-9, "components sum to the step")
    out = {k: v * 1e3 for k, v in ms.items()}
    out["step"] = step * 1e3
    out["accept"] = full.accept
    out["per_token"] = step * 1e3 / full.accept
    out["bound"] = dict(main.bound)
    # raw evaluator components for traceability (the 'ms' dict that model/chassis.py evaluate reports)
    out["raw"] = dict(nonexpert=full.t_nonexpert * 1e3, expert=full.t_expert * 1e3, attn=full.t_attn * 1e3,
                      comm=full.t_comm * 1e3, fixed=full.t_fixed * 1e3, draft=full.t_draft * 1e3)
    out["per_token_parts"] = {k: out[k] / full.accept for k in ("weights", "kv", "compute", "exchange", "fixed", "draft", "group")}
    return out


def _cache_has(c):
    """gpu_reference writes its cache on a miss; refuse to run rather than touch a result file."""
    cache = c.get("cache") or E.CACHE
    key = f"{c['model']}|{c['prec']}|{U}|mid" + ("" if c["isl"] == E.ISL else f"|{c['isl']}")
    if key not in json.loads(Path(cache).read_text()):
        raise KeyError(f"reference {key} missing from {cache}; not computing it here")


def chassis_case(sys_key, sd, ck, c):
    d = sd["d"]
    _cache_has(c)
    with basis(c):
        s = E.score(d, [(c["model"], c["prec"], U, c["isl"])], include_layouts=True)
        b, I = E.build_design(d, "mid")
        _, tau, cf, em = E.SETTING
        P = MC.chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
        P = E.serving_params(P) if E.SERVING_TERM else P
        drafts = GB.drafts_for(c["model"], True)
        ev = MC.evaluate(b, c["model"], c["prec"], c["isl"], c["osl"], 1 / U, P, drafts=drafts)
        g = E.gpu_reference(c["model"], c["prec"], U, "mid", c["isl"])
    key = [k for k in s if k.startswith(f"ratio_{c['model']}_{U}")][0]
    lay = s["layouts"][key.replace("ratio_", "")]
    close(ev["tok_s"], lay["tok_s"], 1e-9, f"{sys_key} {ck} evaluate == score layout")
    ctx = c["isl"] + c["osl"] / 2
    dev = b["device"]
    dec = decompose(dev, c["model"], c["prec"], ev["width"], ev["ep"], ev["dpattn"], ev["attn_tp"] if ev["dpattn"] else None,
                    ev["batch"], ctx, P, ev["draft"], pp=ev["pp"])
    close(dec["per_token"], ev["tpot_ms"], 1e-6, f"{sys_key} {ck} per-token time")
    for k in ("nonexpert", "expert", "attn", "comm", "fixed"):
        close(dec["raw"][k], ev["ms"][k], 1e-9, f"{sys_key} {ck} raw {k}")
    bmax = max_batch(dev, c["model"], c["prec"], ev["width"], ev["dpattn"], c["isl"] + c["osl"], pp=ev["pp"],
                     attn_tp=ev["attn_tp"] if ev["dpattn"] else None)
    cost = s["price_usd"] + s["power_kw_provisioned"] * E.PER_KW_4YR
    gp = g["price_usd"] + E.GPU_KW * E.PER_KW_4YR
    ratio = (ev["tok_s"] / cost) / (g["tok_s"] / gp)
    close(ratio, s[key], 1e-3, f"{sys_key} {ck} ratio recomputed")
    users_box = ev["groups"] * ev["batch"] * ev["pp"]
    return dict(system=sys_key, label=sd["label"], design=d, design_src=sd["src"], chips=d["chips"],
                layout=dict(width=ev["width"], ep=ev["ep"], dpattn=ev["dpattn"], attn_tp=ev["attn_tp"], pp=ev["pp"],
                            replicas=ev["groups"], draft=ev["draft"]),
                users_per_replica=ev["batch"], users_per_box=users_box, users_per_chip=users_box / d["chips"],
                kv_room_users_per_replica=bmax, kv_headroom=bmax / ev["batch"], kv_limited=ev["kv_limited"],
                binding="KV capacity" if ev["kv_limited"] else "step-time budget",
                tok_s_box=ev["tok_s"], tpot_ms=ev["tpot_ms"], ms=dec,
                price_usd=s["price_usd"], power_kw_provisioned=s["power_kw_provisioned"], cost_4yr_usd=cost,
                b300_ref_tok_s=g["tok_s"], b300_cost_4yr_usd=gp, ratio_steady=ratio, ratio_steady_file=s[key],
                box_tbs=b["bw_total_tbs"], box_tb=b["mem_gb_total"] / 1e3, box_pf_fp8=b["fp8_total_pf"])


def b300_case(ck, c, f_meas):
    P = c["P_gpu"]
    with basis(c):
        m = GB.best_at_target("b300", c["model"], c["prec"], c["isl"] + c["osl"] / 2, c["isl"] + c["osl"], 1 / U, P, mtp=True)
    ctx = c["isl"] + c["osl"] / 2
    dev = HW["b300"]
    a = m["attn_tp"] if m["dpattn"] else None
    dec = decompose(dev, c["model"], c["prec"], m["tp"], m["ep"], m["dpattn"], a, m["batch"], ctx, P, m["draft"], chassis=False)
    close(dec["per_token"], m["tpot_ms"], 1e-6, f"B300 {ck} per-token")
    bmax = max_batch(dev, c["model"], c["prec"], m["tp"], m["dpattn"], c["isl"] + c["osl"], attn_tp=a)
    reps = 8 // m["tp"]
    model_tok = 8 * m["tok_s_gpu"]
    close(model_tok, reps * m["batch"] / (m["tpot_ms"] / 1e3), 1e-9, "B300 tokens = replicas x users / tpot")
    return dict(system="b300", label="HGX B300 (8 GPUs)", chips=8,
                layout=dict(width=m["tp"], ep=m["ep"], dpattn=m["dpattn"], attn_tp=m["attn_tp"], pp=1, replicas=reps,
                            draft=m["draft"]),
                users_per_replica=m["batch"], users_per_box=reps * m["batch"], users_per_chip=reps * m["batch"] / 8,
                kv_room_users_per_replica=bmax, kv_headroom=bmax / m["batch"], kv_limited=m["kv_limited"],
                binding="KV capacity" if m["kv_limited"] else "step-time budget",
                tok_s_box_model=model_tok, measured_factor=f_meas, tok_s_box_reference=model_tok * f_meas,
                tpot_ms=m["tpot_ms"], ms=dec, cost_4yr_usd=E.GPU_KW * E.PER_KW_4YR + 425e3)


def main():
    D, C = designs(), cases()
    import run_exp03 as R
    import calibrate_gpu as CG
    CG.set_lengths("measured")
    R.measured_frontier.__dict__.pop("pts", None)
    hook = [json.loads(l) for l in (RES / "EXP44/hook/hook.jsonl").read_text().splitlines() if l.strip()]
    q53 = load("EXP53/qwen3_spec.json")
    e47 = load("EXP47/applied.json")["families"]
    e57 = load("EXP57/applied.json")
    c52 = load("EXP52/central.json")
    e63 = load("EXP63/llama50_spec.json")["cells"]
    f_r1 = R.gpu_side("deepseek_v3", "fp4", U, GB.fitted_params())["model_correction"]
    close(f_r1, e57["f_r1"], 1e-3, "R1 measured / model factor")
    out = dict(meta=dict(tool="tools/bottleneck.py", u_tok_s_per_user=U, budget_ms=1e3 / U, f_r1=f_r1,
                         f_qwen=e57["f_primary"], per_kw_4yr=E.PER_KW_4YR, b300_price=425e3, b300_kw=E.GPU_KW,
                         note="steady model at each headline's own basis; serving term off (real traffic enters as the "
                              "replay factor); speculation on both sides"), cases={})
    for ck, c in C.items():
        row = dict(title=c["title"], alpha=c["alpha"], systems={})
        # B300
        if ck == "r1":
            fm = f_r1
        elif ck.startswith("qwen3"):
            fm = f_r1                                 # the GPU-favourable end; the Qwen-family factor is the other end
        else:
            fm = 1.0                                  # Llama: B300 calibrated on measured Llama runs, no borrowed factor
        bb = b300_case(ck, c, fm)
        row["systems"]["b300"] = bb
        for sk, sd in D.items():
            try:
                r = chassis_case(sk, sd, ck, c)
            except Exception as e:  # noqa: BLE001 - a layout that does not exist is recorded
                r = dict(system=sk, error=f"{type(e).__name__}: {e}")
            row["systems"][sk] = r
        # ------------------------------------------------------------- assert against the headline files, add real traffic
        for sk, r in row["systems"].items():
            if sk == "b300" or "error" in r:
                continue
            r["b300_ref_over_model"] = r["b300_ref_tok_s"] / bb["tok_s_box_model"]
            if ck == "r1":
                close(r["b300_ref_tok_s"], bb["tok_s_box_model"] * f_r1, 1e-6, "R1 B300 reference = model x factor")
                h = next((x for x in hook if x.get("design") and x.get("corrected_r1")
                          and E.validate(json.loads(json.dumps(x["design"]))) == r["design"]), None)
                if h:
                    close(r["ratio_steady"], h["r1_steady_serving_off"], 2e-4, f"R1 {sk} steady vs EXP44 hook")
                    r["traffic_factor"] = h["best_factor"]
                    r["ratio_real_traffic"] = r["ratio_steady"] * h["best_factor"]
                    close(r["ratio_real_traffic"], h["corrected_r1"], 2e-4, f"R1 {sk} real traffic vs corrected_r1")
                    r["sources"] = "results/EXP44/hook/hook.jsonl (r1_steady_serving_off, best_factor, corrected_r1)"
                    r["ratio_matching_software"] = r["ratio_real_traffic"] * f_r1
            elif ck.startswith("qwen3"):
                tr = c["trace"]
                close(r["b300_ref_tok_s"], bb["tok_s_box_model"] * f_r1, 1e-6, "Qwen3 B300 reference = model x R1 factor")
                ref = q53["refs"][f"a0.6|{tr}"]["reference"]
                close(r["b300_ref_tok_s"], ref, 1e-6, "Qwen3 B300 reference vs EXP53")
                if sk in q53["families"]:
                    q = q53["families"][sk][f"a0.6|{tr}"]
                    close(r["ratio_steady"], q["steady_spec"], 2e-4, f"Qwen3 {sk} {tr} steady vs EXP53")
                    tf = e47[sk][tr]["applied"] / e47[sk][tr]["steady_length_matched"]
                    r["traffic_factor"] = tf
                    r["traffic_chassis"] = e47[sk][tr]["chassis_factor"]
                    r["traffic_b300"] = e47[sk][tr]["chassis_factor"] / tf
                    r["ratio_real_traffic"] = r["ratio_steady"] * tf
                    close(r["ratio_real_traffic"], e57["families"][sk][tr]["gpu_favourable_r1"], 2e-3,
                          f"Qwen3 {sk} {tr} real traffic vs EXP57 gpu_favourable_r1")
                    r["ratio_real_traffic_qwen_factor"] = e57["families"][sk][tr]["primary"]
                    r["ratio_matching_software"] = r["ratio_real_traffic"] * f_r1
                    r["sources"] = ("results/EXP53/qwen3_spec.json (steady_spec), results/EXP47/applied.json (traffic), "
                                    "results/EXP57/applied.json (gpu_favourable_r1, primary)")
                elif sk == "hbm4_9x6":
                    pb = load("EXP54/partB.json")["q1_hbm4_9x6_175_torus"]
                    close(r["ratio_steady"], pb["proxy"][tr]["steady_spec_r1"], 2e-4, f"Qwen3 9x6 {tr} vs EXP54")
                    r["sources"] = "results/EXP54/partB.json (steady_spec_r1)"
            else:
                tr = c["trace"]
                ref = c52["refs"][f"35|{tr}"]
                close(r["b300_ref_tok_s"], ref["spec_model"], 1e-6, "Llama B300 reference vs EXP52 central")
                close(bb["tok_s_box_model"], ref["spec_model"], 1e-6, "Llama B300 model")
                if sk in c52["families"]:
                    x = c52["families"][sk][f"{tr}|u35"]
                    s1 = x["gain_chassis"] * x["steady_central"] * ref["C_trt"] / ref["spec_model"]
                    close(r["ratio_steady"], s1, 2e-3, f"Llama {sk} steady (with drafts) vs EXP52 central")
                    tf = x["applied_central"] / x["steady_central"]
                    r["traffic_factor"] = tf
                    r["ratio_real_traffic"] = r["ratio_steady"] * tf
                    close(r["ratio_real_traffic"], x["applied_central_spec"], 2e-3, f"Llama {sk} vs applied_central_spec")
                    close(x["applied_central_spec"], e63[f"{sk}|{tr}|u35|a0.708"]["central_spec"], 1e-3, "EXP63 cell")
                    r["ratio_r1_uplift_bound"] = e63[f"{sk}|{tr}|u35|a0.708"]["bound_spec"]
                    r["sources"] = "results/EXP52/central.json, results/EXP63/llama50_spec.json (central_spec, bound_spec)"
            # tokens per box in the same space: ratio x chassis cost / B300 cost (final_readings' identity)
            r["tok_s_box_over_b300_ref"] = r["tok_s_box"] / r["b300_ref_tok_s"]
            close(r["ratio_steady"], r["tok_s_box_over_b300_ref"] * r["b300_cost_4yr_usd"] / r["cost_4yr_usd"], 1e-9,
                  "ratio identity")
            r["dominant"] = max(("weights", "kv", "compute", "exchange", "fixed", "draft"), key=lambda k: r["ms"][k])
        bb["dominant"] = max(("weights", "kv", "compute", "exchange", "fixed", "draft"), key=lambda k: bb["ms"][k])
        out["cases"][ck] = row
        print(ck, {k: (round(v.get("ratio_steady", 0), 3), round(v.get("users_per_box", 0)),
                       v.get("binding"), v.get("dominant")) for k, v in row["systems"].items() if "error" not in v}, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, float):
            return round(o, 6) if math.isfinite(o) else None
        return o
    (OUT / "analysis.json").write_text(json.dumps(clean(out), indent=1))
    print("wrote", OUT / "analysis.json")


if __name__ == "__main__":
    main()
