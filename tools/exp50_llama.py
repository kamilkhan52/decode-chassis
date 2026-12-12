"""EXP50 amendment B: Llama-3.1-70B FP8 at 50 tok/s per user on EXP45 arm C's 24k Bailian windows: AISim B300 (TP1/2/4, best
per window), the like-for-like Llama B300 table (EXP47 amendment A scale, extended batch rows), the three EXP44 seeds (extended
tables); EXP49 goodput rule (TPOT <= 20 ms and p90 TTFT <= 2 s); EXP47 asymmetric rule. Not under nice.
Run: python3 -B tools/exp50_llama.py       Output: results/EXP50/llama_u50.json (rewritten per finished cell)
"""
import json
import os
import sys
from pathlib import Path

U = 50
os.environ.update(AISIM_MODEL="nvidia/Llama-3.1-70B-Instruct-FP8", KV_BYTES="163840", GOODPUT_TTFT_MS="2000",
                  GOODPUT_TTFT_PCT="p90", GOODPUT_TPOT_MS=str(1000 / U), EXP45_CRASH_AS_FAIL="1")
os.environ.pop("GPU_LAYOUT", None)
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import fidelity as F  # noqa: E402
from search import evaluator as E  # noqa: E402
import chassis_timing_table as CT  # noqa: E402
import exp47_llama as L  # noqa: E402

OUT = ROOT / "results" / "EXP50"
BASE = OUT / "llama_u50"
TR = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
      "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
FAMS = ("hbm4", "hbm3e", "gddr7_fanout")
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
    pb = rp.part_b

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
                p90_ttft_ms=sel.get("p90_ttft_ms"), window_share=sel.get("window_share"))


def factor(cells, tr):
    t, s = cells[f"{tr}|trace"], cells[f"{tr}|synthetic"]
    return (t["output_tok_s"] / s["output_tok_s"] if s["output_tok_s"] else None,
            all((c["window_share"] or 0) >= 0.5 for c in (t, s)))


def cells_for(res, key, rp, target, c0):
    d = res.setdefault(key, dict(cells={}))
    for tr in TR:
        for mean in (False, True):
            k = f"{tr}|{'synthetic' if mean else 'trace'}"
            if k not in d["cells"]:
                d["cells"][k] = cell(rp, target, tr, mean, c0)
                (OUT / "llama_u50.json").write_text(json.dumps(res, indent=1, default=float))
                print(key, k, d["cells"][k], flush=True)
    for tr in TR:
        d[f"factor_{tr}"], d[f"qualified_{tr}"] = factor(d["cells"], tr)
    return d


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    op = OUT / "llama_u50.json"
    res = json.loads(op.read_text()) if op.exists() else {}
    save = lambda: op.write_text(json.dumps(res, indent=1, default=float))  # noqa: E731
    for tp in (1, 2, 4):
        cells_for(res, f"gpu_tp{tp}", module(BASE / f"work_gpu_tp{tp}", tp), "gpu", 256)
    best = {tr: max((f"gpu_tp{tp}" for tp in (1, 2, 4)), key=lambda k: res[k]["cells"][f"{tr}|trace"]["output_tok_s"])
            for tr in TR}
    res["gpu_best"] = best
    # Like-for-like Llama B300 table at 50 tok/s, batch rows to its KV capacity at 1k context
    P = L.fitted_params()
    s = json.loads((ROOT / "results/EXP47/llama_table.json").read_text())["scale_B"]
    L.U = float(U)
    t = L.table(P, s)
    cap = t["kv_capacity_tokens_per_replica"] / 1024
    pc = t["provider_config"]
    batches = sorted(set(pc["batch"]) | {float(x) for x in (384, 512, 768, 1024, 1536, 2048) if x <= cap} | {float(round(cap))})
    pc.update(batch=batches, decode_ms=[[L.step_ms(b, c, P, s) for c in pc["context"]] for b in batches])
    wd = BASE / "work_b300_table"
    wd.mkdir(parents=True, exist_ok=True)
    p = wd / "b300_llama_u50.json"
    p.write_text(json.dumps(t))
    p.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
    tb = cells_for(res, "gpu_table", module(wd), str(p), max(8, int(t["model_operating_point"]["batch_per_replica"] * L.REP)))
    save()
    F.SERVING = dict(model="llama31_70b", prec="fp8", isl=8192, osl=1024, u=float(U), traces=tuple(TR))
    F._replay_module = lambda w: module(w)
    F.gpu_reference = lambda tr: dict(factor=res[best[tr]][f"factor_{tr}"] or tb[f"factor_{tr}"],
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
            save()
            continue
        row = dict(layout=r["layout"], cells=r["cells"])
        for tr in TR:
            a = r["adjustments"][f"slowest|{tr}"]
            st = sc[fam]["llama"][f"{tr}|u{U}"]["steady"]
            g = res[best[tr]]
            cf = a["chassis_factor"]
            ai = st * cf / g[f"factor_{tr}"] if (cf and g[f"factor_{tr}"]) else None
            tt = st * cf / tb[f"factor_{tr}"] if (cf and tb[f"factor_{tr}"]) else None
            if ai is None:
                q, app = a["qualified"] and tb[f"qualified_{tr}"], tt
            else:
                q = a["qualified"] and g[f"qualified_{tr}"]
                app = min(ai, tt) if (tb[f"qualified_{tr}"] and tt) else ai
            row[tr] = dict(steady=st, chassis_factor=cf, qualified=q, with_aisim_b300=ai, with_table_b300=tt, applied=app,
                           held_at_35=sc[fam]["llama"][f"{tr}|u{U}"]["traffic"])
        fams[fam] = row
        save()
        print(fam, {tr: (round(row[tr]["applied"] or 0, 3), round(row[tr]["held_at_35"] or 0, 3), row[tr]["qualified"])
                    for tr in TR}, flush=True)


if __name__ == "__main__":
    main()
