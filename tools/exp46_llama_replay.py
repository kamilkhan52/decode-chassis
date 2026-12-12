"""EXP46: the HBM designs (EXP44 seeds) on Llama-3.1-70B FP8 real traffic, EXP45 arm C's 24k Bailian windows, against AISim's
B300 at its best dense layout per trace. Preregistered: experiments/EXP46_llama70b_hbm_replay.md. Not under nice.
Run: python3 -B tools/exp46_llama_replay.py [gpu] [family ...]    (gpu rows first; reruns skip finished pieces)
Output: results/EXP46/gpu.json, results/EXP46/<family>.json
"""
import json
import os
import sys
import time
from pathlib import Path

os.environ.update(AISIM_MODEL="nvidia/Llama-3.1-70B-Instruct-FP8", KV_BYTES="163840")
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results" / "EXP46"
TRACES = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
          "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
F.SERVING = dict(model="llama31_70b", prec="fp8", isl=8192, osl=1024, u=35.0, traces=tuple(TRACES))
FAMILIES = ("hbm4", "hbm3e", "gddr7_fanout")
GPU_TP = (1, 2, 4)


def gpu_rows() -> dict:
    gp = OUT / "gpu.json"
    res = json.loads(gp.read_text()) if gp.exists() else {}
    for tp in GPU_TP:
        rp = F._replay_module(OUT / f"work_gpu_tp{tp}")
        rp.TRACES.update(TRACES)
        rp.gpu_decode = lambda max_seq, tp=tp: dict(parallelism=dict(tensor=tp, replicas=8 // tp),
                                                    scheduler=dict(max_sequences=max_seq))
        for tr in TRACES:
            k = f"tp{tp}|{tr}"
            if k in res:
                continue
            cells = {}
            for mean in (False, True):
                g = rp.goodput("gpu", tr, mean, 256, include_runs=True)
                sel = g.get("selected") or {}
                cells["synthetic" if mean else "trace"] = dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"],
                                                              median_tpot_ms=g.get("median_tpot_ms"), window_share=sel.get("window_share"))
            t, m = cells["trace"], cells["synthetic"]
            res[k] = dict(cells=cells, factor=t["output_tok_s"] / m["output_tok_s"] if m["output_tok_s"] else None,
                          qualified=all((c["window_share"] or 0) >= 0.5 for c in cells.values()))
            gp.write_text(json.dumps(res, indent=1))
            print("gpu", k, res[k], flush=True)
    best = {}
    for tr in TRACES:
        k = max((f"tp{tp}|{tr}" for tp in GPU_TP), key=lambda k: res[k]["cells"]["trace"]["output_tok_s"])
        best[tr] = dict(layout=k.split("|")[0], factor=res[k]["factor"], trace_tok_s=res[k]["cells"]["trace"]["output_tok_s"],
                        qualified=res[k]["qualified"])
    res["best"] = best
    gp.write_text(json.dumps(res, indent=1))
    return best


def main():
    args = sys.argv[1:]
    OUT.mkdir(parents=True, exist_ok=True)
    best = gpu_rows()
    print("gpu best", best, flush=True)
    if args == ["gpu"]:
        return
    os.environ["EXP45_CRASH_AS_FAIL"] = "1"
    orig = F._replay_module

    def replay_module(workdir):
        rp = orig(workdir)
        rp.TRACES.update(TRACES)
        pb = rp.part_b

        def part_b(target, trace, concs, mean_lengths=False):     # EXP45 arm C's crash-as-failure rule
            try:
                return pb(target, trace, concs, mean_lengths)
            except RuntimeError as e:
                # 23:50 deviation (after HBM4's first run): AISim also refuses a run whose request count (10 x concurrency
                # for mean-length controls) exceeds its host-memory budget ("resource_limited"); a capacity-bound design
                # queues instead of slowing, so the bracket climbs past its plateau. Count it as a failure, as the crash.
                if "chassis_table" not in str(e) and "resource_limited" not in str(e):
                    raise
                return [dict(run=f"crash_c{concs[0]}", concurrency=concs[0], median_tpot_ms=float("inf"),
                             p90_tpot_ms=float("inf"), output_tok_s=0.0, window_share=None, crashed=str(e)[:200])]
        rp.part_b = part_b
        return rp
    F._replay_module = replay_module
    F.gpu_reference = lambda tr: dict(factor=best[tr]["factor"], trace_tok_s=best[tr]["trace_tok_s"])
    for fam in [a for a in args if a != "gpu"] or FAMILIES:
        p = OUT / f"{fam}.json"
        if p.exists():
            continue
        d = E.validate(json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["design"])
        t0 = time.time()
        E.SERVING_TERM = False
        steady = E.score(d, [("llama31_70b", "fp8", 35)])["ratio_llama31_70b_35"]
        E.SERVING_TERM = True
        row = dict(family=fam, design=d, steady_llama_serving_off=steady, gpu_best=best)
        try:
            r = F.serving_slowest(d, OUT / f"work_{fam}", modes=("slowest",))
            row.update(replay=r, factor=r["factor"], corrected_llama=round(steady * r["factor"], 4) if r["factor"] else None)
        except (Exception, SystemExit) as e:  # noqa: BLE001
            row["error"] = f"{type(e).__name__}: {e}"[:400]
        row["seconds"] = round(time.time() - t0, 1)
        p.write_text(json.dumps(row, indent=1, default=float))
        print(fam, row.get("corrected_llama"), row.get("factor"), row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
