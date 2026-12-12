"""EXP45 review check (c): AISim goodput at exactly 8,192 in / 1,024 out on both sides (preregistered in
experiments/EXP45_qwen3_hbm_replay.md, 2026-12-11 23:35). Compares AISim chassis ÷ AISim B300 with the step model's ratio.
Not under nice (AISim calls os.nice itself). Reruns reuse finished AISim runs (cached by run name).
Output: results/EXP45/fixed8k.json (rewritten after every finished cell).
Run: python3 -B tools/exp45_fixed8k.py [hbm3e gddr7_fanout]
"""
import json
import os
import sys
from pathlib import Path

os.environ.update(AISIM_MODEL="Qwen/Qwen3-235B-A22B-FP8", KV_BYTES="96256")   # EXP17/EXP20/EXP45 settings
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results/EXP45/fixed8k.json"
WORK = ROOT / "results/EXP45/work_fixed8k"
TRACE = WORK / "fixed_8k_1k.jsonl"
MODEL_GPU_TOK_S = 19830.3          # model/gpu_baseline.py, B300 Qwen3 FP8 35 tok/s per user 8k/1k, uncorrected (gpu_side)


def main(fams):
    WORK.mkdir(parents=True, exist_ok=True)
    TRACE.write_text(json.dumps(dict(input_length=8192, output_length=1024, timestamp=0, hash_ids=[])) + "\n")
    rp = F._replay_module(WORK)
    rp.TRACES["fixed8k"] = TRACE
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    todo = [("gpu", "gpu", 567)]
    for fam in fams:
        arm = json.loads((ROOT / f"results/EXP45/armB_{fam}.json").read_text())
        op = arm["replay"]["layout"]
        c0 = max(8, int(op["batch_per_replica"] * op["replicas"]))
        for mode in ("slowest", "balanced"):
            # Copy the table under a family-specific name: exp13_replay caches runs by table stem (t_<mode> collided).
            src = ROOT / f"results/EXP45/work_B_{fam}/t_{mode}.json"
            dst = WORK / f"{fam}_{mode}.json"
            dst.write_text(src.read_text())
            dst.with_suffix(".provider.json").write_text(src.with_suffix(".provider.json").read_text())
            todo.append((f"{fam}|{mode}", str(dst), c0))
            res.setdefault("model", {})[fam] = dict(chassis_tok_s=arm["replay"]["adjustments"]["slowest|blcoder"]["steady_model_tok_s"],
                                                   steady_qwen3_serving_off=arm["steady_qwen3_serving_off"])
    for key, target, c0 in todo:
        if key in res.get("cells", {}):
            continue
        g = rp.goodput(target, "fixed8k", True, c0, include_runs=True)
        sel = g.get("selected") or {}
        res.setdefault("cells", {})[key] = dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"],
                                               median_tpot_ms=g.get("median_tpot_ms"), window_share=sel.get("window_share"),
                                               n_runs=len(g.get("runs", {})))
        print(key, res["cells"][key], flush=True)
        OUT.write_text(json.dumps(res, indent=1))
    gpu = res["cells"]["gpu"]["output_tok_s"]
    res["gpu_aisim_over_model"] = gpu / MODEL_GPU_TOK_S
    for fam, m in res.get("model", {}).items():
        mr = m["chassis_tok_s"] / MODEL_GPU_TOK_S
        for mode in ("slowest", "balanced"):
            c = res["cells"].get(f"{fam}|{mode}")
            if not c:
                continue
            ar = c["output_tok_s"] / gpu
            m[f"{mode}_aisim_ratio"] = ar
            m[f"{mode}_aisim_over_model"] = ar / mr
            m["chassis_aisim_over_model_" + mode] = c["output_tok_s"] / m["chassis_tok_s"]
        m["model_ratio"] = mr
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "cells"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:] or ["hbm3e", "gddr7_fanout"])
