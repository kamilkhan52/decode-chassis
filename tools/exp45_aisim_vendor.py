"""EXP45 review check (d): AISim's own B300 decode against NVIDIA's TensorRT-LLM 1.2.1 numbers at 1k in / 8k out
(preregistered in experiments/EXP45_qwen3_hbm_replay.md, 2026-12-11 23:50). 4 GPUs, attention DP 4, EP 4, FP4 models.
Not under nice (AISim calls os.nice itself; exp13_replay runs it with nice 10). Reruns reuse finished runs.
Output: results/EXP45/aisim_vendor.json.  Run: python3 -B tools/exp45_aisim_vendor.py
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["EXP_DIR"] = "EXP45/work_aisim_vendor"
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp13_replay as rp  # noqa: E402

OUT = ROOT / "results/EXP45/aisim_vendor.json"
CASES = {"qwen3": dict(model="nvidia/Qwen3-235B-A22B-NVFP4", kv=96256, page=4938, page_b200=3881),
         "r1": dict(model="nvidia/DeepSeek-R1-NVFP4", kv=35136, page=6235, page_b200=4228)}
CONCS = (256, 512, 1024, 1500)
N_REQ = 1500


def main(only=None):
    res = json.loads(OUT.read_text()) if OUT.exists() else {}
    res["source"] = "https://nvidia.github.io/TensorRT-LLM/1.2.1/developer-guide/perf-overview.html (B300 beta, DEP4, FP4, 1k/8k)"
    for key, c in CASES.items():
        if only and key not in only:
            continue
        rp.MODEL, rp.KV_BYTES = c["model"], c["kv"]
        rows = res.setdefault(key, {}).setdefault("runs", {})
        for conc in CONCS:
            if str(conc) in rows:
                continue
            dec = dict(parallelism=dict(attention_data=4, moe_expert=4, replicas=1),
                       scheduler=dict(max_sequences=max(conc, 64)))
            src = dict(type="synthetic", input_tokens=1024, output_tokens=8192)
            try:
                r = rp.run(f"V_{key}_1k8k_c{conc}", rp.config(dec, src, conc, N_REQ))
                w = r["window"]
                rows[str(conc)] = dict(wholerun_tok_s=r["output_throughput_tok_s"], wholerun_per_gpu=r["output_throughput_tok_s"] / 4,
                                       window_tok_s=w["tok_s"], window_per_gpu=w["tok_s"] / 4,
                                       median_tpot_ms=r["median_tpot_ms"], window_share=w.get("window_share"))
            except Exception as e:      # record and continue (e.g. capacity)
                rows[str(conc)] = dict(error=str(e)[-400:])
            print(key, conc, rows[str(conc)], flush=True)
            OUT.write_text(json.dumps(res, indent=1))
        ok = [v for v in rows.values() if "wholerun_per_gpu" in v]
        if ok:
            best = max(v["wholerun_per_gpu"] for v in ok)
            res[key].update(best_per_gpu=best, page=c["page"], aisim_over_page=best / c["page"],
                            aisim_over_page_b200=best / c["page_b200"])
        OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "runs"} for k, v in res.items() if isinstance(v, dict)}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:] or None)
