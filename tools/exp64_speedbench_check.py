"""EXP64: check the GPU step model against SPEED-Bench (arXiv 2604.09557v2, Table 10): Llama-3.3-70B on 1x B200, TP1,
batch 16, EAGLE-3 draft length 3, plain step t_ar and speculative step t_sd measured, AL per split.  BF16 assumed (not stated;
the measured 19.6 ms plain step fits BF16 weights, FP8 would be ~10 ms).  ctx = ISL + 300 (OSL not stated).  alpha solved
from AL = (1 - a^4) / (1 - a).  The model's draft path is the MTP path (one extra layer + LM head per draft token).
Output results/EXP64/speedbench_check.json.  Run: python3 -B tools/exp64_speedbench_check.py
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from model.gpu_step import step_time  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402

ROWS = [("high", 1024, 19.6, 25.9, 2.12, 1.63), ("low", 1024, 19.6, 25.9, 2.93, 2.23),
        ("high", 2048, 20.4, 27.5, 1.86, 1.39), ("low", 2048, 20.4, 27.5, 2.59, 1.91),
        ("high", 8192, 25.2, 34.1, 1.17, 0.85), ("low", 8192, 25.2, 34.1, 1.19, 0.87)]


def alpha(al, d=3):
    lo, hi = 0.0, 0.999
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if (1 - m ** (d + 1)) / (1 - m) < al else (lo, m)
    return (lo + hi) / 2


def main():
    P0 = fitted_params()
    f = json.loads((ROOT / "results/EXP52/fit.json").read_text())
    sel = lambda d: {k: d[k] for k in ("tau_layer", "tau_coll")}  # noqa: E731
    out = {}
    for name, P in (("r1_current", P0), ("llama_refit", replace(P0, **sel(f["refit"]))),
                    ("llama_refit_trt", replace(P0, **sel(f["refit_trt"])))):
        res = []
        for sp, isl, tar, tsd, al, su in ROWS:
            ctx, a = isl + 300, alpha(al)
            t0 = step_time("b200", "llama31_70b", "bf16", 1, 1, False, 16, ctx, P).tpot
            t3 = step_time("b200", "llama31_70b", "bf16", 1, 1, False, 16, ctx, replace(P, mtp_alpha=a), draft=3).tpot
            res.append(dict(split=sp, isl=isl, alpha=round(a, 3), t_ar_model_ms=round(t0 * 1e3, 2), t_ar_meas_ms=tar,
                            plain_pred_over_meas=round(t0 * 1e3 / tar, 3), speedup_model=round(t0 / t3, 3),
                            speedup_meas=su, speedup_model_over_meas=round(t0 / t3 / su, 3)))
            print(name, res[-1], flush=True)
        out[name] = res
    (ROOT / "results/EXP64").mkdir(parents=True, exist_ok=True)
    (ROOT / "results/EXP64/speedbench_check.json").write_text(json.dumps(dict(
        source="SPEED-Bench arXiv 2604.09557v2 Table 10, verified on arxiv.org/html 2026-12-12",
        assumptions=__doc__, results=out), indent=1))


if __name__ == "__main__":
    main()
