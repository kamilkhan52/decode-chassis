"""EXP76 exploratory addendum (not preregistered): factor on each measured Pareto run at its own TPOT (as EXP74's R1 witness).
Run: python3 -B tools/exp76_pareto_points.py -> results/EXP76/pareto_points.json"""
import json, sys
from dataclasses import replace
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
C.set_lengths("measured")
fj = json.loads((ROOT / "results/EXP52/fit.json").read_text())
P = replace(fitted_params(), tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"])
raw = json.loads((C.RAW / "bench_Llama-3.3-70B-Instruct-FP8.json").read_text())
out = []
for prec in ("fp8", "fp4"):
    for isl, osl in ((1024, 1024), (1024, 8192), (8192, 1024)):
        pts = [(1 / x["metrics"]["median_tpot"], x["metrics"]["output_tput_per_gpu"], x["decode_tp"], x["conc"], x["framework"])
               for x in raw if (x["hardware"], x["precision"], x["isl"], x["osl"], x["spec_method"]) == ("b200", prec, isl, osl, "none")
               and x["metrics"].get("median_tpot") and x["metrics"].get("output_tput_per_gpu")]
        pts.sort(key=lambda p: -p[0])
        par, best = [], -1
        for p in pts:                      # Pareto: faster-first, keep runs that raise throughput
            if p[1] > best:
                par.append(p); best = p[1]
        for u, tput, tp, conc, fw in sorted(par):
            m = best_at_target("b200", "llama31_70b", "fp8", isl + osl / 2, isl + osl, 1 / u, P, mtp=True)
            f = tput / m["tok_s_gpu"] if m else None
            out.append(dict(prec=prec, isl=isl, osl=osl, u=u, tok_s_gpu=tput, tp=tp, conc=conc, framework=fw, factor=f))
            print(prec, isl, osl, f"{u:6.1f}", round(tput), tp, conc, fw, f and round(f, 3))
(ROOT / "results/EXP76/pareto_points.json").write_text(json.dumps(out, indent=1))
