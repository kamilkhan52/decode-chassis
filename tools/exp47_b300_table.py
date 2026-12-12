"""EXP47: the B300's traffic factor timed like the chassis (preregistered experiments/EXP47_b300_traffic_factor_like_for_like.md).
Builds a chassis_table-format table for the HGX B300 from our GPU step model (Qwen3-235B FP8, tp8 ep8, attention data parallel,
8 groups), in two speed variants (A raw; B step times / s so that throughput at 35 tok/s per user, 8k/1k, equals the
evaluator's reference 30,653 tok/s per server), and replays it on EXP45 arm C's 24k Bailian windows through the same grouped,
slowest-group path as the chassis. Not under nice.  Output results/EXP47/b300_table.json (rewritten per finished cell).
Run: python3 -B tools/exp47_b300_table.py
"""
import json
import os
import sys
from pathlib import Path

os.environ.update(AISIM_MODEL="Qwen/Qwen3-235B-A22B-FP8", KV_BYTES="96256")
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import fidelity as F  # noqa: E402
from search import evaluator as E  # noqa: E402
from model.gpu_step import step_time, max_batch  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402

OUT = ROOT / "results" / "EXP47"
TRACES = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
          "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
MODEL, PREC, ISL, OSL, U = "qwen3_235b", "fp8", 8192, 1024, 35.0
TP = EP = 8
REF = E.gpu_reference(MODEL, PREC, 35)["tok_s"]          # 30,653 tok/s per server (model x 1.546)


def step_ms(B, c, P, s=1.0):
    return step_time("b300", MODEL, PREC, TP, EP, True, float(B), float(c), P, attn_tp=1).t_step * 1e3 / s


def op_point(P, s):
    """Largest batch with TPOT <= 1/U at the mean context; tok/s per server."""
    ctx = ISL + OSL / 2
    bmax = max_batch("b300", MODEL, PREC, TP, True, ISL + OSL, attn_tp=1)
    lo, hi = 1.0, float(bmax)
    if step_ms(hi, ctx, P, s) <= 1e3 / U:
        lo = hi
    else:
        for _ in range(50):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if step_ms(mid, ctx, P, s) <= 1e3 / U else (lo, mid)
    return lo, lo / (step_ms(lo, ctx, P, s) / 1e3), bmax


def table(P, s):
    B0, tok, bmax = op_point(P, s)
    batches = sorted({1, 2, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048, 3072, 4096}
                     | {int(round(bmax)), int(round(bmax * 1.25)) + 1})
    batches = [x for x in batches if x <= max(2, bmax * 1.3)]
    contexts = sorted({256, 1024, 2048, 4096, 6144, 8192, 8704, 9216, 12288, 16384, 24576, 32768, 49152, 65536, 98304, 135168})
    tab = [[step_ms(B, c, P, s) for c in contexts] for B in batches]
    return dict(provider_config=dict(batch=[float(x) for x in batches], context=[float(c) for c in contexts], decode_ms=tab,
                                     prefill_ms_per_token=0.0, prefill_fixed_ms=0.0, estimation_mode="chassis_table",
                                     label=f"b300 model table {MODEL} {PREC} s={s:.4f}"),
                replicas=1, replica_width_chips=TP, ep=EP, dpattn=True, attn_tp=1, kv_bytes_per_token=96256.0,
                kv_capacity_tokens_per_replica=int(bmax * (ISL + OSL)), max_batch_at_ctx_max=bmax,
                model_operating_point=dict(batch_per_replica=B0, tok_s_chassis=tok, scale=s))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    P = fitted_params()
    _, tok_raw, _ = op_point(P, 1.0)
    lo, hi = 1.0, 3.0                                   # variant B: throughput at the TPOT target = reference
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if op_point(P, mid)[1] < REF else (lo, mid)
    s_ref = (lo + hi) / 2
    res_p = OUT / "b300_table.json"
    res = json.loads(res_p.read_text()) if res_p.exists() else {}
    res.update(reference_tok_s=REF, model_tok_s=tok_raw, scale_B=s_ref)
    for var, s in (("B", s_ref), ("A", 1.0)):
        t = table(P, s)
        g = F.grouped_tables(t)
        wd = OUT / f"work_{var}"
        wd.mkdir(parents=True, exist_ok=True)
        rp = F._replay_module(wd)
        rp.TRACES.update(TRACES)
        pb = rp.part_b

        def part_b(target, trace, concs, mean_lengths=False, pb=pb):   # EXP45 arm C's crash-as-failure rule (deviation 23:45)
            try:
                return pb(target, trace, concs, mean_lengths)
            except RuntimeError as e:
                if "chassis_table" not in str(e) and "resource_limited" not in str(e):
                    raise
                return [dict(run=f"crash_c{concs[0]}", concurrency=concs[0], median_tpot_ms=float("inf"),
                             p90_tpot_ms=float("inf"), output_tok_s=0.0, window_share=None, crashed=str(e)[:200])]
        rp.part_b = part_b
        p = wd / "b300_slowest.json"
        p.write_text(json.dumps(g["tables"]["slowest"]))
        p.with_suffix(".provider.json").write_text(json.dumps(g["tables"]["slowest"]["provider_config"]))
        v = res.setdefault(var, dict(scale=s, op=t["model_operating_point"], groups=g["groups"], cells={}))
        c0 = max(8, int(t["model_operating_point"]["batch_per_replica"]))
        for tr in TRACES:
            for mean in (False, True):
                k = f"{tr}|{'synthetic' if mean else 'trace'}"
                if k in v["cells"]:
                    continue
                r = rp.goodput(str(p), tr, mean, c0, include_runs=True)
                sel = r.get("selected") or {}
                v["cells"][k] = dict(concurrency=r["concurrency"], output_tok_s=r["output_tok_s"],
                                     median_tpot_ms=r.get("median_tpot_ms"), window_share=sel.get("window_share"))
                res_p.write_text(json.dumps(res, indent=1))
                print(var, k, v["cells"][k], flush=True)
            tc, sc = v["cells"][f"{tr}|trace"], v["cells"][f"{tr}|synthetic"]
            v[f"factor_{tr}"] = tc["output_tok_s"] / sc["output_tok_s"] if sc["output_tok_s"] else None
            v[f"qualified_{tr}"] = all((c["window_share"] or 0) >= 0.5 for c in (tc, sc))
        res_p.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("A", "B")}),
          {var: {k: v for k, v in res[var].items() if k.startswith(("factor", "qualified"))} for var in ("A", "B")})


if __name__ == "__main__":
    main()
