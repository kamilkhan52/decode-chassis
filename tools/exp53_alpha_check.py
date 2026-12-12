"""EXP53 review fix B2 (Fable review, results/EXP53/review_fable_2026-12-12.md): check the step model's speculative-decoding
path run by run against InferenceX, as EXP03 did. For each (GPU, framework, model, precision) group of disaggregated 8k-in /
1k-out decode runs with both spec_method none and mtp rows: bias = median over rows of predicted ÷ measured time per output
token (measured-lengths mode, decode-only prediction at the run's batch; MTP rows at the best draft depth 1-3 for the given
alpha). Speed-up error = bias(mtp) ÷ bias(none) inverted (model speed-up ÷ measured); alpha_match = the acceptance that makes
bias(mtp) = bias(none). Output results/EXP53/alpha_check.json.  Run: python3 -B tools/exp53_alpha_check.py
"""
import json
import math
import statistics as st
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402
from model.gpu_step import step_time  # noqa: E402

C.set_lengths("measured")
P0 = fitted_params()


def pred(r, P, spec):
    def t(d):
        return step_time(r["hw"], r["model"], r["prec"], r["tp"], r["ep"], r["dpattn"], r["batch"], r["ctx"], P,
                         draft=d).tpot
    return min(t(d) for d in (1, 2, 3)) if spec else t(0)


def bias(rows, P, spec):
    return st.median(math.log(pred(r, P, spec) / r["tpot"]) for r in rows)


def main():
    pts = [dict(r, spec=False) for r in C.load_points("none")] + [dict(r, spec=True) for r in C.load_points("mtp")]
    groups = {}
    for r in pts:
        if r["disagg"] and (r["isl"], r["osl"]) == (8192, 1024):
            groups.setdefault((r["hw"], r["framework"], r["model"], r["prec"]), []).append(r)
    out = {}
    for g, rows in sorted(groups.items()):
        a, b = [r for r in rows if not r["spec"]], [r for r in rows if r["spec"]]
        if len(a) < 3 or len(b) < 3:
            continue
        b0 = bias(a, P0, False)
        b1 = bias(b, replace(P0, mtp_alpha=0.708), True)
        lo, hi = 0.2, 0.95                      # bias(mtp) falls as alpha rises (faster predicted)
        for _ in range(30):
            mid = (lo + hi) / 2
            if bias(b, replace(P0, mtp_alpha=mid), True) > b0:
                lo = mid
            else:
                hi = mid
        out["|".join(g)] = dict(n_none=len(a), n_mtp=len(b), bias_none=math.exp(b0), bias_mtp_a0708=math.exp(b1),
                                speedup_model_over_measured=math.exp(b0 - b1), alpha_match=(lo + hi) / 2)
        print("|".join(g), len(a), len(b), round(math.exp(b0 - b1), 3), round((lo + hi) / 2, 3), flush=True)
    (ROOT / "results/EXP53/alpha_check.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
