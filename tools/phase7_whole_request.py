"""Phase 7 (EXP45 review finding 6): whole-request cost when prefill runs on GPUs for both sides (the chassis is decode-only).
x = B300 GPU-seconds of prefill per output token ÷ B300 GPU-seconds of decode per output token; whole-request ratio =
(1 + x) ÷ (1/R + x), R = chassis ÷ B300 decode ratio per four-year $ (prefill priced at the B300's cost per GPU-second).
Prefill FLOPs per request from the model shape (tools/exp45_vendor_check.prefill_flops); effective prefill rate per B300 GPU
1.3 PFLOP/s (fitted to NVIDIA's aggregated max-load page, EXP45 check b) to 3.0 PFLOP/s [estimate: ~65 % of FP8 dense];
decode rate = the evaluator's B300 reference rule (step model × R1's 1.546) at the window's mean lengths.
Output results/PHASE7/whole_request.json.  Run: python3 -B tools/phase7_whole_request.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from model import arch  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from exp45_vendor_check import prefill_flops  # noqa: E402

UPLIFT = 1.546
RATES = {"low_eff": 1.3e15, "high_eff": 3.0e15}
CASES = {"qwen3_chat": ("qwen3_235b", "fp8", 2151, 416, False), "qwen3_coding": ("qwen3_235b", "fp8", 5836, 796, False),
         "llama_chat": ("llama31_70b", "fp8", 2151, 416, False), "llama_coding": ("llama31_70b", "fp8", 5836, 796, False),
         "r1_mooncake": ("deepseek_v3", "fp4", 11500, 270, True)}


def main():
    W = arch.load_workloads()["models"]
    P = fitted_params()
    ap = json.loads((ROOT / "results/EXP47/applied.json").read_text())["families"]
    ll = json.loads((ROOT / "results/EXP46/length_rescore.json").read_text())["families"]
    lr = json.loads((ROOT / "results/EXP45/length_rescore.json").read_text())["families"]
    la = json.loads((ROOT / "results/EXP47/llama_table.json").read_text())["applied"]
    e49 = ROOT / "results/EXP51/applied_llama.json"             # EXP51 (12 Dec): steady-window p99 TTFT rule
    if not e49.exists():
        e49 = ROOT / "results/EXP49/applied_p90_2000.json"      # EXP49 (12 Dec): TTFT-limited goodput + extended tables
    if e49.exists():
        la = {f: {tr: v for tr, v in row.items() if v["qualified"]}
              for f, row in json.loads(e49.read_text())["families"].items()}
    R = {"qwen3_chat": {f: ap[f]["bltraceA"]["applied"] for f in ap}, "qwen3_coding": {f: ap[f]["blcoder"]["applied"] for f in ap},
         "llama_chat": {f: la[f]["bltraceA"]["applied"] for f in la if "bltraceA" in la[f]},   # EXP47 A / EXP49 rule
         "llama_coding": {f: la[f]["blcoder"]["applied"] for f in la if "blcoder" in la[f]},
         "r1_mooncake": {f: lr[f]["r1"]["length_matched"] for f in lr}}
    e52 = ROOT / "results/EXP52/applied.json"                   # EXP52 (12 Dec): Llama B300 reference calibrated on Llama
    e52r = json.loads((ROOT / "results/EXP52/refs.json").read_text()) if e52.exists() else None
    if e52.exists():
        a52 = json.loads(e52.read_text())["families"]
        R["llama_chat"] = {f: a52[f]["bltraceA|u35"]["applied_new"] for f in a52}
        R["llama_coding"] = {f: a52[f]["blcoder|u35"]["applied_new"] for f in a52}
    out = {}
    for c, (mk, prec, isl, osl, mtp) in CASES.items():
        m = best_at_target("b300", mk, prec, isl + osl / 2, isl + osl, 1 / 35.0, P, mtp=mtp)
        dec_tok_s_gpu = m["tok_s_gpu"] * UPLIFT
        if e52r and mk == "llama31_70b":                          # EXP52 reference (strongest of A, B, B_trt)
            dec_tok_s_gpu = e52r[f"35|{isl}|{osl}"]["reference"] / 8
        pf = prefill_flops(W[mk], isl) / osl                      # FLOPs per output token
        row = dict(isl=isl, osl=osl, decode_tok_s_per_gpu=dec_tok_s_gpu, prefill_flops_per_out_tok=pf, designs={})
        for k, rate in RATES.items():
            x = (pf / rate) / (1 / dec_tok_s_gpu)
            row[f"x_{k}"] = x
            for f, r in R[c].items():
                row["designs"].setdefault(f, dict(decode_only=r))[f"whole_{k}"] = (1 + x) / (1 / r + x)
        out[c] = row
        print(c, "x", round(row["x_low_eff"], 2), round(row["x_high_eff"], 2),
              {f: (round(v["decode_only"], 2), round(v["whole_low_eff"], 2), round(v["whole_high_eff"], 2)) for f, v in row["designs"].items()})
    (ROOT / "results/PHASE7/whole_request.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
