"""EXP08 runner (experiments/EXP08_sparse_attention_long_context.md): DeepSeek-V3.2 (sparse attention) at long context.
Usage: nice python3 -B tools/run_exp08.py [--workers 2]   -> results/EXP08/isl_<n>/cases/*.json, results/EXP08/summary.json
Reruns skip finished cases.
"""
from __future__ import annotations

import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

OUT = ROOT / "results" / "EXP08"
OSL = 1024
SETTINGS = ("gpu_equal_overheads", "reference")


def jobs():
    js = [("deepseek_v32", isl, u, s) for isl in (131072, 65536, 32768) for u in (35, 20, 50) for s in SETTINGS]
    js += [("deepseek_v3", 131072, 35, s) for s in SETTINGS]
    return js


def job(args):
    model, isl, u, setting = args[:4]
    eta = args[4] if len(args) > 4 else None
    import calibrate_gpu as C
    import model.chassis as Ch
    import run_exp02 as R2
    import run_exp06 as E6
    from run_exp04 import _setup
    C.set_lengths("measured")
    R = _setup(Ch.load_inputs(3), OUT / (f"isl_{isl}" if eta is None else f"eta_{eta:.3f}/isl_{isl}"))
    if eta is not None:
        from dataclasses import replace
        base = R.params_for
        R.params_for = lambda s: (lambda sc_p: (sc_p[0], replace(sc_p[1], eta_attn=eta)))(base(s))

    def gpu_side(mk, prec, uu, P):
        from model.gpu_baseline import best_at_target
        m = best_at_target("b300", mk, prec, isl + OSL / 2, isl + OSL, 1 / uu, P, mtp=True)
        mt = 8 * m["tok_s_gpu"] if m else 0.0
        R.ISL, R2.ISL = 8192, 8192                     # DeepSeek-R1's measured / model factor is taken at 8k/1k
        try:
            f = E6.gpu_side("deepseek_v3", "fp4", uu, P)["model_correction"]
        finally:
            R.ISL, R2.ISL = isl, isl
        return dict(gpu_tok_s=mt * f, gpu_model_tok_s=mt, gpu_measured_tok_s=0.0, gpu_measured_extrapolated=False,
                    model_correction=f, gpu_draft=m["draft"] if m else None,
                    gpu_layout=(f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} attn_tp={m['attn_tp']} d={m['draft']} "
                                f"batch={m['batch']:.0f}" if m else ""))

    R.gpu_side = gpu_side
    R.ISL, R.OSL, R2.ISL, R2.OSL = isl, OSL, isl, OSL
    r = R.run_case((model, "fp4", u, setting))
    b = r["best"]
    per = b["tok_s_per_kusd"] / r["gpu_tok_s_per_kusd"] if b else None
    thr = b["tok_s"] / r["gpu_tok_s"] if b else None
    return dict(model=model, isl=isl, u=u, setting=setting, eta_attn=eta, per_usd=round(per, 3) if per else None,
                throughput=round(thr, 3) if thr else None, correction=round(r["model_correction"], 3),
                per_usd_shared=round(per * r["model_correction"], 3) if per else None,
                throughput_shared=round(thr * r["model_correction"], 3) if thr else None,
                gpu_tok_s=round(r["gpu_tok_s"]), gpu_layout=r["gpu_layout"],
                design=(f"{b['chips']} x {b['units']} {b['mem']} x {b['cap_gb']} GB, {b['flop_per_byte']} FLOP/B, "
                        f"{b['lanes']} lanes, draft {b['draft']}, batch {b['batch']:.0f}, {b['mem_tb']} TB, "
                        f"${b['price_usd']:,}") if b else None,
                best_by_mem={k: round(v["tok_s_per_kusd"] / r["gpu_tok_s_per_kusd"], 3)
                             for k, v in r["best_by_mem"].items()})


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 2
    js = jobs()
    out = OUT / "summary.json"
    if "--eta" in sys.argv:
        etas = [float(x) for x in sys.argv[sys.argv.index("--eta") + 1].split(",")]
        js = [(m, 131072, 35, "gpu_equal_overheads", e) for e in etas for m in ("deepseek_v32", "deepseek_v3")]
        out = OUT / "summary_eta.json"
    rows = []
    with ProcessPoolExecutor(workers) as ex:
        for r in ex.map(job, js):
            print(json.dumps(r), flush=True)
            rows.append(r)
    out.write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
