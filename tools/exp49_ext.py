"""EXP49 amendment A: extended-batch replay tables for the two plain capacity-bound cases (HBM4 per chip on Llama-3.1-70B;
EXP47's Llama B300 table), goodput with the TTFT rule (p90 <= 2 s) on EXP45 arm C's 24k Bailian windows.
Preregistered: experiments/EXP49_capacity_bound_goodput.md (amendment A). Not under nice.
Run: python3 -B tools/exp49_ext.py      Output: results/EXP49/ext.json
"""
import json
import os
import sys
from pathlib import Path

# Optional argv: limit_ms pct (sensitivity; output ext_<pct>_<ms>.json). Default p90 <= 2,000 ms -> ext.json.
LIM, PCT = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("2000", "p90")
os.environ.update(AISIM_MODEL="nvidia/Llama-3.1-70B-Instruct-FP8", KV_BYTES="163840",
                  GOODPUT_TTFT_MS=LIM, GOODPUT_TTFT_PCT=PCT)
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import fidelity as F  # noqa: E402
from search import evaluator as E  # noqa: E402
from chassis_timing_table import make_table  # noqa: E402
import exp47_llama as L  # noqa: E402

OUT = ROOT / "results/EXP49"
TR = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
      "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}


def module(wd):
    rp = F._replay_module(wd)
    rp.TRACES.update(TR)
    pb = rp.part_b

    def part_b(target, trace, concs, mean_lengths=False):     # crash / refusal as failure (EXP45-47 runners)
        try:
            return pb(target, trace, concs, mean_lengths)
        except RuntimeError as e:
            if "chassis_table" not in str(e) and "resource_limited" not in str(e):
                raise
            return [dict(run=f"crash_c{concs[0]}", concurrency=concs[0], median_tpot_ms=float("inf"),
                         p90_tpot_ms=float("inf"), output_tok_s=0.0, window_share=None, crashed=str(e)[:200])]
    rp.part_b = part_b
    return rp


def same_inside(old, new):
    """Rows of the old grid must be reproduced exactly in the extended table."""
    o, n = old["provider_config"], new["provider_config"]
    assert o["context"] == n["context"]
    bad = 0
    for i, b in enumerate(o["batch"]):
        j = n["batch"].index(b)
        bad += sum(abs(x - y) > 1e-9 for x, y in zip(o["decode_ms"][i], n["decode_ms"][j]))
    return bad == 0


def hbm4_table():
    d = E.validate(json.loads((ROOT / "results/EXP46/hbm4.json").read_text())["design"])
    old = json.loads((ROOT / "results/EXP46/work_hbm4/t_slowest.json").read_text())
    cap = old["kv_capacity_tokens_per_replica"] / 1024
    E.SERVING_TERM = True
    t = make_table(d, "llama31_70b", "fp8", 8192, 1024, 35.0, batch_cap=cap)
    return t, old, cap


def llama_b300_table():
    P = L.fitted_params()
    s = json.loads((ROOT / "results/EXP47/llama_table.json").read_text())["scale_B"]
    old = json.loads((ROOT / "results/EXP47/work_llama_B/b300_llama.json").read_text())
    t = L.table(P, s)
    cap = t["kv_capacity_tokens_per_replica"] / 1024
    pc = t["provider_config"]
    batches = sorted(set(pc["batch"]) | {float(x) for x in (384, 512, 768, 1024, 1536, 2048) if x <= cap} | {float(round(cap))})
    ctx = pc["context"]
    pc.update(batch=batches, decode_ms=[[L.step_ms(B, c, P, s) for c in ctx] for B in batches],
              label=pc["label"] + f" ext to {round(cap)}")
    return t, old, cap


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    op = OUT / ("ext.json" if (LIM, PCT) == ("2000", "p90") else f"ext_{PCT}_{LIM}.json")
    res = json.loads(op.read_text()) if op.exists() else {}
    for name, build, stem in (("hbm4", hbm4_table, "t_ext"), ("llama_b300", llama_b300_table, "b300_llama_ext")):
        t, old, cap = build()
        ok = same_inside(old, t)
        wd = OUT / f"work_{name}_ext"
        wd.mkdir(parents=True, exist_ok=True)
        p = wd / f"{stem}.json"
        p.write_text(json.dumps(t))
        p.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
        row = res.setdefault(name, dict(batch_cap=cap, grid_top_old=old["provider_config"]["batch"][-1],
                                        grid_top_new=t["provider_config"]["batch"][-1], inside_rows_identical=ok, cells={}))
        if not ok:
            raise SystemExit(f"{name}: extended table changes rows inside the old grid")
        rp = module(wd)
        reps = int(t["replicas"])
        c0 = max(8, int(old["model_operating_point"]["batch_per_replica"] * reps))
        for tr in TR:
            for mean in (False, True):
                k = f"{tr}|{'synthetic' if mean else 'trace'}"
                if k in row["cells"]:
                    continue
                g = rp.goodput(str(p), tr, mean, c0, include_runs=True)
                sel = g.get("selected") or {}
                row["cells"][k] = dict(concurrency=g["concurrency"], per_replica=g["concurrency"] / reps,
                                       output_tok_s=g["output_tok_s"], median_tpot_ms=g.get("median_tpot_ms"),
                                       p90_ttft_ms=sel.get("p90_ttft_ms"), window_share=sel.get("window_share"),
                                       n_runs=len(g.get("runs", {})))
                op.write_text(json.dumps(res, indent=1, default=float))
                print(name, k, row["cells"][k], flush=True)
        for tr in TR:
            t_, s_ = row["cells"][f"{tr}|trace"], row["cells"][f"{tr}|synthetic"]
            row[f"factor_{tr}"] = t_["output_tok_s"] / s_["output_tok_s"] if s_["output_tok_s"] else None
            row[f"qualified_{tr}"] = all((c["window_share"] or 0) >= 0.5 for c in (t_, s_))
        op.write_text(json.dumps(res, indent=1, default=float))
        print(name, {k: v for k, v in row.items() if k.startswith(("factor", "qualified"))}, flush=True)


if __name__ == "__main__":
    main()
