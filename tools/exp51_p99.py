"""EXP51: replay goodput with a steady-window p99 TTFT limit (2 s) on the Llama (EXP46 / EXP49-A) and Qwen3 35 tok/s
(EXP45 arm C / EXP47) cells, in fresh work folders; compares with EXP49's rule. Preregistered:
experiments/EXP51_steady_window_p99_ttft.md. Not under nice. AISim prediction.json deleted after each run (disk).
Run: python3 -B tools/exp51_p99.py [llama|qwen ...]      Output: results/EXP51/cells.json
"""
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
os.environ.update(GOODPUT_TTFT_MS="2000", GOODPUT_TTFT_PCT="win_p99", EXP45_CRASH_AS_FAIL="1")
os.environ.pop("GPU_LAYOUT", None)
os.environ.pop("GOODPUT_TPOT_MS", None)
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results" / "EXP51"
TR = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
      "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
QWEN = dict(AISIM_MODEL="Qwen/Qwen3-235B-A22B-FP8", KV_BYTES="96256")
LLAMA = dict(AISIM_MODEL="nvidia/Llama-3.1-70B-Instruct-FP8", KV_BYTES="163840")
R = ROOT / "results"


def ch(t):
    return max(8, int(t["model_operating_point"]["batch_per_replica"] * t["replicas"]))


SPECS = {"llama": [("L_gpu_tp2", LLAMA, "gpu", 256, 2),
                   ("L_hbm4", LLAMA, R / "EXP49/work_hbm4_ext/t_ext.json", ch, None),
                   ("L_hbm3e", LLAMA, R / "EXP46/work_hbm3e/t_slowest.json", ch, None),
                   ("L_gddr7_fanout", LLAMA, R / "EXP46/work_gddr7_fanout/t_slowest.json", ch, None),
                   ("L_b300_table", LLAMA, R / "EXP49/work_llama_b300_ext/b300_llama_ext.json",
                    lambda t: max(8, int(t["model_operating_point"]["batch_per_replica"] * 4)), None)],
         "qwen": [("Q_gpu", QWEN, "gpu", 256, None),
                  ("Q_hbm4", QWEN, R / "EXP45/work_C_hbm4_slowest/t_slowest.json", ch, None),
                  ("Q_hbm3e", QWEN, R / "EXP45/work_C_hbm3e_slowest/t_slowest.json", ch, None),
                  ("Q_gddr7_fanout", QWEN, R / "EXP45/work_C_gddr7_fanout_slowest/t_slowest.json", ch, None),
                  ("Q_b300_table", QWEN, R / "EXP47/work_B/b300_slowest.json",
                   lambda t: max(8, int(t["model_operating_point"]["batch_per_replica"])), None)]}


def module(env, wd, tp):
    os.environ.update(env)
    rp = F._replay_module(wd)
    rp.TRACES.update(TR)
    if tp:
        rp.gpu_decode = lambda max_seq, tp=tp: dict(parallelism=dict(tensor=tp, replicas=8 // tp),
                                                    scheduler=dict(max_sequences=max_seq))
    run0, pb = rp.run, rp.part_b

    def run(name, cfg):
        r = run0(name, cfg)
        shutil.rmtree(rp.RUNS / f"out_{name}", ignore_errors=True)      # ~46 MB prediction.json per run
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


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    op = OUT / "cells.json"
    res = json.loads(op.read_text()) if op.exists() else {}
    for group in sys.argv[1:] or ["llama", "qwen"]:
        for name, env, target, c0r, tp in SPECS[group]:
            wd = OUT / name
            wd.mkdir(parents=True, exist_ok=True)
            if target == "gpu":
                tpath, c0 = "gpu", c0r
            else:
                dst = wd / Path(target).name                                # copy the table into the fresh folder
                shutil.copy(target, dst)
                shutil.copy(Path(target).with_suffix(".provider.json"), dst.with_suffix(".provider.json"))
                tpath, c0 = str(dst), c0r(json.loads(Path(target).read_text()))
            rp = module(env, wd, tp)
            for tr in TR:
                for mean in (False, True):
                    k = f"{name}|{tr}|{'synthetic' if mean else 'trace'}"
                    if k in res:
                        continue
                    g = rp.goodput(tpath, tr, mean, c0, include_runs=True)
                    sel = g.get("selected") or {}
                    res[k] = dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"],
                                  median_tpot_ms=g.get("median_tpot_ms"), window_share=sel.get("window_share"),
                                  win_p99_ttft_ms=sel.get("win_p99_ttft_ms"), win_p90_ttft_ms=sel.get("win_p90_ttft_ms"),
                                  p90_ttft_ms=sel.get("p90_ttft_ms"), n_runs=len(g.get("runs", {})))
                    op.write_text(json.dumps(res, indent=1, default=float))
                    print(k, res[k]["concurrency"], round(res[k]["output_tok_s"] or 0), res[k]["win_p99_ttft_ms"], flush=True)


if __name__ == "__main__":
    main()
