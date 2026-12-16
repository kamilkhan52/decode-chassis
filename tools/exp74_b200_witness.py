"""EXP74 exploratory addendum: measured / model factor on each disaggregated DeepSeek-R1 8k/1k Pareto run (InferenceX), B200 and B300,
FP4 and FP8, to see how the factor behaves inside the B300 FP4 frontier's 42.5-95.2 tok/s gap.
Run: python3 -B tools/exp74_b200_witness.py  ->  results/EXP74/b200_witness.json"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C
C.set_lengths("measured")
from exp01_report import pareto
from model.gpu_baseline import best_at_target, fitted_params
P = fitted_params()
pts = C.load_points("none") + C.load_points("mtp")
out = {}
for hw, prec in (("b200", "fp4"), ("b300", "fp4"), ("b300", "fp8"), ("b200", "fp8")):
    sel = [(1 / r["tpot"], 8 * r["batch"] / r["tpot"] / r["tp"], r["spec"]) for r in pts
           if (r["hw"], r["model"], r["prec"], r["isl"], r["osl"]) == (hw, "deepseek_v3", prec, 8192, 1024) and r["disagg"]]
    rows = []
    for u, g, *_ in pareto(sel):
        m = best_at_target(hw, "deepseek_v3", prec, 8192 + 512, 9216, 1 / u, P, mtp=True)
        mt = 8 * m["tok_s_gpu"] if m else 0.0
        rows.append(dict(u=u, measured_tok_s=g, model_tok_s=mt, factor=g / mt if mt else None))
    out[f"{hw}|{prec}"] = rows
    print(hw, prec, [(round(r["u"], 1), round(r["factor"], 3) if r["factor"] else None) for r in rows])
(ROOT / "results/EXP74/b200_witness.json").write_text(json.dumps(out, indent=1))
