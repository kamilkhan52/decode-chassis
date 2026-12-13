"""EXP66 step 2 (preregistered in experiments/EXP66_qwen3_long_conversation_replay.md, "Known limits"): the B300's traffic
factor timed like the chassis on the full Mooncake conversation window: EXP47's B300 step-model table (Qwen3-235B FP8, tp8 ep8,
attention data parallel, 8 groups; variant B scaled so throughput at 35 tok/s, 8k/1k, equals the evaluator reference; variant A
raw), replayed through the same grouped slowest-group path, same goodput rule as tools/exp66_conv_replay.py (amendment A).
EXP47's asymmetric rule: if this B300 loses less to traffic than AISim's B300, the chassis adjustments are cut by the ratio.
Run: python3 -B tools/exp66_b300_table.py     Output: results/EXP66/b300_table.json
"""
import json
import os
import sys
from pathlib import Path

os.environ.update(GOODPUT_TTFT_MS="2000", GOODPUT_TTFT_PCT="win_p90")
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp47_b300_table as T  # noqa: E402
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results/EXP66"
TR = "mcconv"
TRACE = OUT / "traces/conv_full_s4.8.jsonl"


def main():
    P = T.fitted_params()
    s_ref = json.loads((ROOT / "results/EXP47/b300_table.json").read_text())["scale_B"]
    res_p = OUT / "b300_table.json"
    res = json.loads(res_p.read_text()) if res_p.exists() else {}
    res["scale_B"] = s_ref
    for var, s in (("B", s_ref), ("A", 1.0)):
        t = T.table(P, s)
        g = F.grouped_tables(t)
        wd = OUT / f"work_b300_{var}"
        wd.mkdir(parents=True, exist_ok=True)
        rp = F._replay_module(wd)
        rp.TRACES[TR] = TRACE
        pb = rp.part_b

        def part_b(target, trace, concs, mean_lengths=False, pb=pb):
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
        for mean in (False, True):
            k = "synthetic" if mean else "trace"
            if k in v["cells"]:
                continue
            r = rp.goodput(str(p), TR, mean, c0, include_runs=True)
            sel = r.get("selected") or {}
            v["cells"][k] = dict(concurrency=r["concurrency"], output_tok_s=r["output_tok_s"],
                                 median_tpot_ms=r.get("median_tpot_ms"), window_share=sel.get("window_share"))
            res_p.write_text(json.dumps(res, indent=1))
            print(var, k, v["cells"][k], flush=True)
        tc, sc = v["cells"]["trace"], v["cells"]["synthetic"]
        v["factor"] = tc["output_tok_s"] / sc["output_tok_s"] if sc["output_tok_s"] else None
        v["qualified"] = all((c["window_share"] or 0) >= 0.5 for c in (tc, sc))
        res_p.write_text(json.dumps(res, indent=1))
        for q in wd.rglob("out_*/*"):
            if q.name in ("prediction.json", "execution-events.jsonl"):
                q.unlink()
    print({var: (res[var]["factor"], res[var]["qualified"]) for var in ("B", "A")})


if __name__ == "__main__":
    main()
