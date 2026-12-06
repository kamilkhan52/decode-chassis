#!/usr/bin/env python3
"""EXP32 post-hoc diagnostic (not a gate): multiply each zero-parameter prediction by the AISim even-work adjustment of the
evaluator's own layout on that trace (EXP31 balanced arm), i.e. separate the non-skew trace effect from the skew term.
Reads results/EXP32/validation.json and results/EXP31/analysis.json; writes results/EXP32/posthoc_beta.json."""
import json, math, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from exp32_validate import gate
from fidelity_run import write
v = json.loads((ROOT / "results/EXP32/validation.json").read_text())
a = json.loads((ROOT / "results/EXP31/analysis.json").read_text())["rows"]
pts = []
for p in v["zero_parameter"]["points"]:
    beta = a[p["design"]]["adjustments"][f"balanced|{p['trace']}"]["adjustment"]
    q = dict(p, beta=beta, pred=p["pred"] * beta)
    q["err"] = q["pred"] / q["aisim"] - 1
    pts.append(q)
g = gate(pts)
write(ROOT / "results/EXP32/posthoc_beta.json", dict(points=pts, gate=g))
print(json.dumps(g, indent=1, default=float))
for p in pts:
    print(f"  {p['design']:18s} {p['layout']:14s} {p['trace']}: AISim {p['aisim']:.3f} pred {p['pred']:.3f} ({p['err']:+.1%})")
