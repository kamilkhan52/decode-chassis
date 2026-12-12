"""EXP47 amendment A: the B300's Llama-3.1-70B traffic factor timed like the chassis (plain table, TP2 x 4 replicas), on the 24k
Bailian windows; applies EXP47's asymmetric rule to EXP46's length-matched numbers. Not under nice.
Output results/EXP47/llama_table.json.  Run: python3 -B tools/exp47_llama.py
"""
import json
import os
import sys
from pathlib import Path

os.environ.update(AISIM_MODEL="nvidia/Llama-3.1-70B-Instruct-FP8", KV_BYTES="163840")
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import fidelity as F  # noqa: E402
from search import evaluator as E  # noqa: E402
from model.gpu_step import step_time, max_batch  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402

OUT = ROOT / "results" / "EXP47"
TRACES = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
          "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
MODEL, PREC, ISL, OSL, U, TP = "llama31_70b", "fp8", 8192, 1024, 35.0, 2
REP = 8 // TP
REF = E.gpu_reference(MODEL, PREC, 35)["tok_s"]


def step_ms(B, c, P, s=1.0):
    return step_time("b300", MODEL, PREC, TP, 1, False, float(B), float(c), P).t_step * 1e3 / s


def op_point(P, s):
    ctx = ISL + OSL / 2
    bmax = max_batch("b300", MODEL, PREC, TP, False, ISL + OSL)
    lo, hi = 1.0, float(bmax)
    if step_ms(hi, ctx, P, s) <= 1e3 / U:
        lo = hi
    else:
        for _ in range(50):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if step_ms(mid, ctx, P, s) <= 1e3 / U else (lo, mid)
    return lo, REP * lo / (step_ms(lo, ctx, P, s) / 1e3), bmax


def table(P, s):
    B0, tok, bmax = op_point(P, s)
    batches = sorted({1, 2, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384, 512, 768, 1024}
                     | {int(round(bmax)), int(round(bmax * 1.25)) + 1})
    batches = [x for x in batches if x <= max(2, bmax * 1.3)]
    contexts = sorted({256, 1024, 2048, 4096, 6144, 8192, 8704, 9216, 12288, 16384, 24576, 32768, 49152, 65536, 98304, 135168})
    return dict(provider_config=dict(batch=[float(x) for x in batches], context=[float(c) for c in contexts],
                                     decode_ms=[[step_ms(B, c, P, s) for c in contexts] for B in batches],
                                     prefill_ms_per_token=0.0, prefill_fixed_ms=0.0, estimation_mode="chassis_table",
                                     label=f"b300 model table {MODEL} {PREC} tp{TP} s={s:.4f}"),
                replicas=REP, replica_width_chips=TP, ep=1, dpattn=False, attn_tp=None, kv_bytes_per_token=163840.0,
                kv_capacity_tokens_per_replica=int(bmax * (ISL + OSL)), max_batch_at_ctx_max=bmax,
                model_operating_point=dict(batch_per_replica=B0, tok_s_chassis=tok, scale=s))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    P = fitted_params()
    lo, hi = 1.0, 3.0
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if op_point(P, mid)[1] < REF else (lo, mid)
    s = (lo + hi) / 2
    res_p = OUT / "llama_table.json"
    res = json.loads(res_p.read_text()) if res_p.exists() else {}
    t = table(P, s)
    res.update(reference_tok_s=REF, model_tok_s=op_point(P, 1.0)[1], scale_B=s, op=t["model_operating_point"])
    wd = OUT / "work_llama_B"
    wd.mkdir(parents=True, exist_ok=True)
    rp = F._replay_module(wd)
    rp.TRACES.update(TRACES)
    pb = rp.part_b

    def part_b(target, trace, concs, mean_lengths=False):     # crash/refusal-as-failure, as EXP45-47
        try:
            return pb(target, trace, concs, mean_lengths)
        except RuntimeError as e:
            if "chassis_table" not in str(e) and "resource_limited" not in str(e):
                raise
            return [dict(run=f"crash_c{concs[0]}", concurrency=concs[0], median_tpot_ms=float("inf"),
                         p90_tpot_ms=float("inf"), output_tok_s=0.0, window_share=None, crashed=str(e)[:200])]
    rp.part_b = part_b
    p = wd / "b300_llama.json"
    p.write_text(json.dumps(t))
    p.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
    cells = res.setdefault("cells", {})
    c0 = max(8, int(t["model_operating_point"]["batch_per_replica"] * REP))
    for tr in TRACES:
        for mean in (False, True):
            k = f"{tr}|{'synthetic' if mean else 'trace'}"
            if k in cells:
                continue
            r = rp.goodput(str(p), tr, mean, c0, include_runs=True)
            sel = r.get("selected") or {}
            cells[k] = dict(concurrency=r["concurrency"], output_tok_s=r["output_tok_s"], window_share=sel.get("window_share"))
            res_p.write_text(json.dumps(res, indent=1))
            print(k, cells[k], flush=True)
    gpu = json.loads((ROOT / "results/EXP46/gpu.json").read_text())["best"]
    ll = json.loads((ROOT / "results/EXP46/length_rescore.json").read_text())["families"]
    res["applied"] = {}
    for tr in TRACES:
        tc, sc = cells[f"{tr}|trace"], cells[f"{tr}|synthetic"]
        res[f"factor_{tr}"] = tc["output_tok_s"] / sc["output_tok_s"]
        res[f"qualified_{tr}"] = all((c["window_share"] or 0) >= 0.5 for c in (tc, sc))
        for fam, v in ll.items():
            if not v[tr]["qualified"]:
                continue
            row = json.loads((ROOT / f"results/EXP46/{fam}.json").read_text())["replay"]["adjustments"][f"slowest|{tr}"]
            a_ai = v[tr]["steady"] * row["chassis_factor"] / gpu[tr]["factor"]
            a_tb = v[tr]["steady"] * row["chassis_factor"] / res[f"factor_{tr}"]
            res["applied"].setdefault(fam, {})[tr] = dict(with_aisim_b300=a_ai, with_table_b300=a_tb, applied=min(a_ai, a_tb))
    res_p.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("cells", "op")}, indent=1))


if __name__ == "__main__":
    main()
