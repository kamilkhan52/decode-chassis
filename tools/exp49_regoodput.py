"""EXP49: re-derive every EXP45 arm C / EXP46 / EXP47 goodput cell from the cached AISim runs (rule off, uncached runs
forbidden: must reproduce the stored concurrency), then rerun each with the TTFT-limited rule (runs allowed; they land in the
same work folders under the same names). Preregistered: experiments/EXP49_capacity_bound_goodput.md. Not under nice.
Run: python3 -B tools/exp49_regoodput.py [limit_ms] [pct]        (default 2000 p90; output results/EXP49/cells_<pct>_<ms>.json)
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results" / "EXP49"
TR = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
      "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
QWEN = dict(AISIM_MODEL="Qwen/Qwen3-235B-A22B-FP8", KV_BYTES="96256")
LLAMA = dict(AISIM_MODEL="nvidia/Llama-3.1-70B-Instruct-FP8", KV_BYTES="163840")
CUTOFF = 1797062820          # 2026-12-12 00:07:00 PST, EXP49's first run (date -j -f ... +%s)
E45, E46, E47 = ROOT / "results/EXP45", ROOT / "results/EXP46", ROOT / "results/EXP47"


def chassis_c0(t):
    return max(8, int(t["model_operating_point"]["batch_per_replica"] * t["replicas"]))


# (name, env, workdir, target, c0 rule, gpu tensor-parallel layout or None, flagged capacity-bound in EXP46/47)
SPECS = [("E45C_gpu", QWEN, E45 / "work_C_gpu", "gpu", 256, None, False)]
SPECS += [(f"E45C_{f}", QWEN, E45 / f"work_C_{f}_slowest", "t_slowest.json", chassis_c0, None, False)
          for f in ("hbm4", "hbm3e", "gddr7_fanout")]
SPECS += [(f"E47_{v}", QWEN, E47 / f"work_{v}", "b300_slowest.json",
           lambda t: max(8, int(t["model_operating_point"]["batch_per_replica"])), None, False) for v in ("A", "B")]
SPECS += [(f"E46_gpu_tp{tp}", LLAMA, E46 / f"work_gpu_tp{tp}", "gpu", 256, tp, False) for tp in (1, 2, 4)]
SPECS += [(f"E46_{f}", LLAMA, E46 / f"work_{f}", "t_slowest.json", chassis_c0, None, f == "hbm4")
          for f in ("hbm4", "hbm3e", "gddr7_fanout")]
SPECS += [("E47_llama", LLAMA, E47 / "work_llama_B", "b300_llama.json",
           lambda t: max(8, int(t["model_operating_point"]["batch_per_replica"] * 4)), None, "chat_synthetic")]


def module(env, wd, tp, allow_new):
    os.environ.update(env)
    os.environ.pop("GPU_LAYOUT", None)
    rp = F._replay_module(wd)
    rp.TRACES.update(TR)
    if tp:
        rp.gpu_decode = lambda max_seq, tp=tp: dict(parallelism=dict(tensor=tp, replicas=8 // tp),
                                                    scheduler=dict(max_sequences=max_seq))
    run0, pb = rp.run, rp.part_b

    def run(name, cfg):
        j, e = rp.RUNS / f"{name}.json", rp.RUNS / f"{name}.err"
        if not allow_new:
            # Cache-only pass. No JSON before EXP49 started but an error file = a chassis_table crash or a host-memory
            # refusal in the original bracket (AISim's refusal depends on free memory, so a rerun can now succeed):
            # replay it as that failure without running. No trace of the run at all = the bracket path changed.
            if j.exists() and j.stat().st_size > 0 and j.stat().st_mtime < CUTOFF:
                return run0(name, cfg)
            if e.exists():
                raise RuntimeError(f"{name}: chassis_table crash or resource_limited refusal in the original bracket")
            raise LookupError(f"uncached {name}")
        return run0(name, cfg)
    rp.run = run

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


def cell(rp, target, tr, mean, c0):
    g = rp.goodput(target, tr, mean, c0, include_runs=True)
    sel = g.get("selected") or {}
    return dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"], median_tpot_ms=g.get("median_tpot_ms"),
                p90_ttft_ms=sel.get("p90_ttft_ms"), p99_ttft_ms=sel.get("p99_ttft_ms"),
                window_share=sel.get("window_share"), n_runs=len(g.get("runs", {})))


def main():
    lim = sys.argv[1] if len(sys.argv) > 1 else "2000"
    pct = sys.argv[2] if len(sys.argv) > 2 else "p90"
    OUT.mkdir(parents=True, exist_ok=True)
    op = OUT / f"cells_{pct}_{lim}.json"
    res = json.loads(op.read_text()) if op.exists() else {}
    for name, env, wd, target, c0r, tp, flagged in SPECS:
        tpath = str(wd / target) if target != "gpu" else "gpu"
        c0 = c0r if isinstance(c0r, int) else c0r(json.loads((wd / target).read_text()))
        for tr in TR:
            for mean in (False, True):
                k = f"{name}|{tr}|{'synthetic' if mean else 'trace'}"
                if k in res:
                    continue
                os.environ.pop("GOODPUT_TTFT_MS", None)
                old = cell(module(env, wd, tp, allow_new=False), tpath, tr, mean, c0)
                os.environ.update(GOODPUT_TTFT_MS=lim, GOODPUT_TTFT_PCT=pct)
                try:
                    new = cell(module(env, wd, tp, allow_new=True), tpath, tr, mean, c0)
                finally:
                    os.environ.pop("GOODPUT_TTFT_MS", None)
                fl = flagged is True or (flagged == "chat_synthetic" and tr == "bltraceA" and mean)
                res[k] = dict(old=old, new=new, c0=c0, flagged_capacity_bound=fl,
                              unchanged=old["concurrency"] == new["concurrency"])
                op.write_text(json.dumps(res, indent=1, default=float))
                print(k, old["concurrency"], "->", new["concurrency"], round(new["output_tok_s"] or 0),
                      new["p90_ttft_ms"], "flagged" if fl else "", flush=True)
    bad = [k for k, v in res.items() if not v["unchanged"] and not v["flagged_capacity_bound"]]
    res_summary = dict(limit=f"{pct}<={lim}ms", n_cells=len(res), changed_unflagged=bad, gate_pass=not bad,
                       changed_flagged=[k for k, v in res.items() if not v["unchanged"] and v["flagged_capacity_bound"]])
    (OUT / f"gate_{pct}_{lim}.json").write_text(json.dumps(res_summary, indent=1))
    print(json.dumps(res_summary, indent=1))


if __name__ == "__main__":
    main()
