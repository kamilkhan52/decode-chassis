"""EXP06 runner, fallback 2 (experiments/EXP06_symmetric_recalibration.md; both refits failed the acceptance test,
results/EXP06/accept.json and decode_only/accept.json). The step model stays EXP01's (with EXP03's alpha and hidden-size
scaling); the data and code fixes from the EXP03 review apply:
* the measured B300 frontier uses mean lengths and whole-request Little's law (calibrate_gpu.set_lengths("measured"));
* below the slowest measured speed, the GPU is extrapolated with the model's shape, not held flat;
* MTP with pipeline parallelism pays (pp - 1) x t_draft (model/chassis.py);
* chassis inputs v3 with the verified GDDR7 PHY area.
Usage: nice python3 -B tools/run_exp06.py [--workers 4]   -> results/EXP06/cases/*.json (reruns skip finished cases)
"""
from __future__ import annotations

import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from run_exp04 import DS_SETTINGS, OTHER_SETTINGS, SETTINGS, _setup  # noqa: E402

OUT = ROOT / "results" / "EXP06" / "run"     # keeps EXP03's mtp_fit.json (fallback 2), apart from the refits
SPEEDS = (35, 20, 50, 75, 100)


def gpu_side(model, prec, u, P):
    """As run_exp03.gpu_side, but below the slowest measured speed the measurement is scaled by the model's
    throughput ratio between the two speeds (EXP03 review, finding 6)."""
    import run_exp03 as R
    from run_exp02 import ISL, OSL, interp_frontier
    from model.gpu_baseline import best_at_target

    def model_tok(uu):
        m = best_at_target("b300", model, prec, ISL + OSL / 2, ISL + OSL, 1 / uu, P, mtp=True)
        return (8 * m["tok_s_gpu"] if m else 0.0), m

    mt, m = model_tok(u)
    front = R.measured_frontier(model, prec)
    meas, extrap = interp_frontier(front, u), False
    if front and u < front[0][0]:
        m0, _ = model_tok(front[0][0])
        if m0 > 0:
            meas, extrap = front[0][1] * mt / m0, True
    return dict(gpu_tok_s=max(mt, meas), gpu_model_tok_s=mt, gpu_measured_tok_s=meas, gpu_measured_extrapolated=extrap,
                model_correction=max(1.0, meas / mt) if mt else 1.0, gpu_draft=m["draft"] if m else None,
                gpu_layout=(f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} attn_tp={m['attn_tp']} d={m['draft']}" if m else ""))


def job(args):
    model, prec, u, setting = args
    import calibrate_gpu as C
    import model.chassis as Ch
    C.set_lengths("measured")
    R = _setup(Ch.load_inputs(3), OUT)
    R.gpu_side = gpu_side
    r = R.run_case((model, prec, u, setting))
    b = r["best"]
    return (model, u, setting, round(b["tok_s_per_kusd"] / r["gpu_tok_s_per_kusd"], 3) if b else None,
            round(b["tok_s"] / r["gpu_tok_s"], 3) if b else None, round(r["model_correction"], 3))


def jobs():
    from run_exp02 import MODELS
    js = [("deepseek_v3", "fp4", u, s) for u in SPEEDS for s in DS_SETTINGS]
    js += [(m, p, 35, s) for (m, p) in MODELS if m != "deepseek_v3" for s in OTHER_SETTINGS]
    return js


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    with ProcessPoolExecutor(workers) as ex:
        for r in ex.map(job, jobs()):
            print(*r, flush=True)


if __name__ == "__main__":
    main()
