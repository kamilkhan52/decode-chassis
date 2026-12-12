"""EXP50 amendment B, revised (12 Dec 01:50): Llama-3.1-70B FP8 at 50 tok/s per user on EXP45 arm C's 24k Bailian windows, the
reviewed method: AISim B300 TP1/2/4 (best per window), the EXP47-layout Llama table at 50 tok/s, a B300 table in the
reference's own layout (best_at_target, step-time scale to the reference), the three EXP44 seeds on extended tables; goodput
TPOT <= 20 ms and steady-window p99 TTFT <= 2 s (EXP51); applied against the strongest simulated B300; fixed-time +-20 % band.
Preregistered: experiments/EXP50_traffic_factor_by_speed.md. Not under nice; AISim prediction files deleted per run.
Run: python3 -B tools/exp50_llama.py       Output: results/EXP50/llama_u50_v2.json
"""
import json
import os
import shutil
import sys
from dataclasses import replace
from pathlib import Path

U = 50
os.environ.update(AISIM_MODEL="nvidia/Llama-3.1-70B-Instruct-FP8", KV_BYTES="163840", GOODPUT_TTFT_MS="2000",
                  GOODPUT_TTFT_PCT="win_p99", GOODPUT_TPOT_MS=str(1000 / U), EXP45_CRASH_AS_FAIL="1")
os.environ.pop("GPU_LAYOUT", None)
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import fidelity as F  # noqa: E402
from search import evaluator as E  # noqa: E402
import chassis_timing_table as CT  # noqa: E402
import exp47_llama as L  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
import model.chassis as MC  # noqa: E402
from model.gpu_step import step_time, max_batch  # noqa: E402

MODEL, PREC = "llama31_70b", "fp8"
OUT = ROOT / "results" / "EXP50"
BASE = OUT / "llama_u50_v2"
OP = OUT / "llama_u50_v2.json"
TR = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
      "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
LEN = {"bltraceA": (2151, 416), "blcoder": (5836, 796)}
FAMS = ("hbm4", "hbm3e", "gddr7_fanout")
CACHE = json.loads((ROOT / "results/PHASE7/speed_context_gpu_cache.json").read_text())
ORIG = F._replay_module
_make = CT.make_table


def make_ext(design, model, prec, isl, osl, u, batch_cap=None):
    t = _make(design, model, prec, isl, osl, u)
    return _make(design, model, prec, isl, osl, u, batch_cap=t["kv_capacity_tokens_per_replica"] / 1024)


CT.make_table = make_ext


def module(wd, tp=None):
    rp = ORIG(wd)
    rp.TRACES.update(TR)
    assert abs(rp.TPOT_MS - 1000 / U) < 1e-9
    if tp:
        rp.gpu_decode = lambda max_seq, tp=tp: dict(parallelism=dict(tensor=tp, replicas=8 // tp),
                                                    scheduler=dict(max_sequences=max_seq))
    run0, pb = rp.run, rp.part_b

    def run(name, cfg):
        r = run0(name, cfg)
        shutil.rmtree(rp.RUNS / f"out_{name}", ignore_errors=True)
        return r
    rp.run = run

    def part_b(target, trace, concs, mean_lengths=False):
        try:
            return pb(target, trace, concs, mean_lengths)
        except RuntimeError as e:
            if "chassis_table" not in str(e) and "resource_limited" not in str(e):
                raise
            return [dict(run=f"crash_c{concs[0]}", concurrency=concs[0], median_tpot_ms=float("inf"),
                         p90_tpot_ms=float("inf"), output_tok_s=0.0, window_share=None, crashed=str(e)[:200])]
    rp.part_b = part_b
    return rp


def cell(rp, target, tr, mean, c0):
    g = rp.goodput(target, tr, mean, c0, include_runs=True)
    sel = g.get("selected") or {}
    return dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"], median_tpot_ms=g.get("median_tpot_ms"),
                win_p99_ttft_ms=sel.get("win_p99_ttft_ms"), window_share=sel.get("window_share"))


def run_cells(res, key, rp, target, c0, trs=tuple(TR)):
    d = res.setdefault(key, dict(cells={}))
    for tr in trs:
        for mean in (False, True):
            k = f"{tr}|{'synthetic' if mean else 'trace'}"
            if k not in d["cells"]:
                d["cells"][k] = cell(rp, target, tr, mean, c0)
                OP.write_text(json.dumps(res, indent=1, default=float))
                print(key, k, d["cells"][k]["concurrency"], round(d["cells"][k]["output_tok_s"] or 0), flush=True)
        t, s = d["cells"][f"{tr}|trace"], d["cells"][f"{tr}|synthetic"]
        d[f"factor_{tr}"] = t["output_tok_s"] / s["output_tok_s"] if s["output_tok_s"] else None
        d[f"qualified_{tr}"] = all((c["window_share"] or 0) >= 0.5 for c in (t, s))
    return d


def ref_table(tr, P):
    isl, osl = LEN[tr]
    ctx, cmax = isl + osl / 2, isl + osl
    m = GB.best_at_target("b300", MODEL, PREC, ctx, cmax, 1 / U, P, mtp=True)
    tp, ep, dp, a = m["tp"], m["ep"], m["dpattn"], (m["attn_tp"] if m["dpattn"] else None)
    reps = 8 // tp
    step = lambda B, c, s: step_time("b300", MODEL, PREC, tp, ep, dp, float(B), float(c), P, attn_tp=a).t_step * 1e3 / s  # noqa: E731
    bmax = max_batch("b300", MODEL, PREC, tp, dp, cmax, attn_tp=a)

    def op(s):
        lo, hi = 1.0, float(bmax)
        if step(hi, ctx, s) <= 1e3 / U:
            lo = hi
        else:
            for _ in range(50):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if step(mid, ctx, s) <= 1e3 / U else (lo, mid)
        return lo, reps * lo / (step(lo, ctx, s) / 1e3)
    ref = CACHE[f"{MODEL}|{PREC}|{U}|mid|{isl}"]["tok_s"]
    lo, hi = 0.5, 4.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if op(mid)[1] < ref else (lo, mid)
    s = (lo + hi) / 2
    B0, tok = op(s)
    cap = bmax * cmax
    batches = sorted({1, 2, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048, 3072}
                     | {int(round(bmax)), int(round(cap / 1024))})
    batches = [b for b in batches if b <= cap / 1024 + 1]
    contexts = sorted({256, 1024, 2048, 4096, 6144, 8192, 9216, 12288, 16384, 24576, 32768, 49152, 65536, 98304, 135168})
    t = dict(provider_config=dict(batch=[float(b) for b in batches], context=[float(c) for c in contexts],
                                  decode_ms=[[step(b, c, s) for c in contexts] for b in batches],
                                  prefill_ms_per_token=0.0, prefill_fixed_ms=0.0, estimation_mode="chassis_table",
                                  label=f"b300 reference-layout table {MODEL} u{U} {tr} tp{tp} s={s:.4f}"),
             replicas=reps, replica_width_chips=tp, ep=ep, dpattn=dp, attn_tp=a, kv_bytes_per_token=163840.0,
             kv_capacity_tokens_per_replica=int(cap), max_batch_at_ctx_max=bmax,
             model_operating_point=dict(batch_per_replica=B0, tok_s_chassis=tok, scale=s))
    if dp and a and tp // a >= 2:
        t = F.grouped_tables(t)["tables"]["slowest"]
    return t, dict(layout=dict(tp=tp, ep=ep, dpattn=dp, attn_tp=a, replicas=reps), scale=s, reference_tok_s=ref, c0=max(8, int(B0 * reps)))


def steady_k(d, tr, k):
    base = GB.fitted_params

    def fp():
        P = base()
        return replace(P, tau_layer=P.tau_layer * k, tau_coll=P.tau_coll * k, tau_a2a=P.tau_a2a * k)
    GB.fitted_params, MC.fitted_params = fp, fp
    E.SETTING = ("mid", 53 * k, 1.0, 0.62)
    old_cache = E.CACHE
    E.CACHE = OUT / f"llama_fixed_time_cache_k{k}.json"
    isl, osl = LEN[tr]
    E.OSL, E.SERVING_TERM = osl, False
    try:
        r = E.score(d, [(MODEL, PREC, U, isl)])
    finally:
        E.OSL, E.SERVING_TERM = 1024, True
        GB.fitted_params, MC.fitted_params = base, base
        E.SETTING = ("mid", 53, 1.0, 0.62)
        E.CACHE = old_cache
    kk = [x for x in r if x.startswith("ratio_")]
    return r[kk[0]] if kk else None


def main():
    BASE.mkdir(parents=True, exist_ok=True)
    res = json.loads(OP.read_text()) if OP.exists() else {}
    for tp in (1, 2, 4):
        run_cells(res, f"gpu_tp{tp}", module(BASE / f"work_gpu_tp{tp}", tp), "gpu", 256)
    best = {tr: max((f"gpu_tp{tp}" for tp in (1, 2, 4)), key=lambda k: res[k]["cells"][f"{tr}|trace"]["output_tok_s"]) for tr in TR}
    res["gpu_best"] = best
    P = L.fitted_params()
    # EXP47-layout table at 50 tok/s (EXP47 amendment A scale), batch rows to KV capacity
    s = json.loads((ROOT / "results/EXP47/llama_table.json").read_text())["scale_B"]
    L.U = float(U)
    t = L.table(P, s)
    cap = t["kv_capacity_tokens_per_replica"] / 1024
    pc = t["provider_config"]
    bs = sorted(set(pc["batch"]) | {float(x) for x in (384, 512, 768, 1024, 1536, 2048) if x <= cap} | {float(round(cap))})
    pc.update(batch=bs, decode_ms=[[L.step_ms(b, c, P, s) for c in pc["context"]] for b in bs])
    wd = BASE / "work_b300_e47"
    wd.mkdir(parents=True, exist_ok=True)
    p = wd / "b300_e47_u50.json"
    p.write_text(json.dumps(t))
    p.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
    run_cells(res, "gpu_e47_table", module(wd), str(p), max(8, int(t["model_operating_point"]["batch_per_replica"] * L.REP)))
    # Reference-layout tables, one per window
    for tr in TR:
        t, meta = ref_table(tr, P)
        wd = BASE / f"work_b300_ref_{tr}"
        wd.mkdir(parents=True, exist_ok=True)
        p = wd / f"b300ref_{tr}.json"
        p.write_text(json.dumps(t))
        p.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
        d = run_cells(res, f"gpu_ref_{tr}", module(wd), str(p), meta["c0"], trs=(tr,))
        d.update(meta)
    OP.write_text(json.dumps(res, indent=1, default=float))
    # Chassis seeds
    F.SERVING = dict(model=MODEL, prec=PREC, isl=8192, osl=1024, u=float(U), traces=tuple(TR))
    F._replay_module = lambda w: module(w)
    F.gpu_reference = lambda tr: dict(factor=res[best[tr]][f"factor_{tr}"] or 1.0,
                                      trace_tok_s=res[best[tr]]["cells"][f"{tr}|trace"]["output_tok_s"])
    sc = json.loads((ROOT / "results/PHASE7/speed_context.json").read_text())
    fams = res.setdefault("families", {})
    for fam in FAMS:
        if fam in fams and "error" not in fams[fam]:
            continue
        d = E.validate(json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["design"])
        try:
            r = F.serving_slowest(d, BASE / f"work_{fam}", modes=("slowest",))
        except (Exception, SystemExit) as e:  # noqa: BLE001
            fams[fam] = dict(error=f"{type(e).__name__}: {e}"[:300])
            OP.write_text(json.dumps(res, indent=1, default=float))
            continue
        row = dict(layout=r["layout"])
        for tr in TR:
            a = r["adjustments"][f"slowest|{tr}"]
            cf = a["chassis_factor"]
            st = sc[fam]["llama"][f"{tr}|u{U}"]["steady"]
            ref = CACHE[f"{MODEL}|{PREC}|{U}|mid|{LEN[tr][0]}"]["tok_s"]
            V = {}
            for key in (best[tr], "gpu_e47_table", f"gpu_ref_{tr}"):
                v = res[key]
                if v.get(f"factor_{tr}") and v.get(f"qualified_{tr}"):
                    V[key] = max(ref * v[f"factor_{tr}"], v["cells"][f"{tr}|trace"]["output_tok_s"])
            worst = max(V, key=V.get) if V else None
            band = {f"k{k}": steady_k(d, tr, k) for k in (0.8, 1.2)}
            app = st * cf * ref / V[worst] if (worst and cf) else None
            row[tr] = dict(steady=st, chassis_factor=cf, chassis_qualified=a["qualified"], b300_variants=V, binding=worst,
                           applied=app, band={k: (b * app / st if (b and app) else None) for k, b in band.items()})
        fams[fam] = row
        OP.write_text(json.dumps(res, indent=1, default=float))
        print(fam, {tr: (round(row[tr]["applied"] or 0, 3), row[tr]["binding"], row[tr]["chassis_qualified"],
                         {k: round(v or 0, 3) for k, v in row[tr]["band"].items()}) for tr in TR}, flush=True)
    F._replay_module = ORIG


if __name__ == "__main__":
    main()
