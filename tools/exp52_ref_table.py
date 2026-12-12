"""EXP52 check (preregistered, method step 6): the B300 reference-layout table at 50 tok/s rebuilt with the Llama-refit
overheads (TRT refit) and scaled to the EXP52 reference, replayed on both 24k Bailian windows like EXP50 amendment B.
Run (not under nice): python3 -B tools/exp52_ref_table.py     Output: results/EXP52/ref_table_u50.json
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp50_llama as X  # noqa: E402

OUT = ROOT / "results" / "EXP52"
X.OP = OUT / "ref_table_u50.json"
X.BASE = OUT / "ref_table_u50"
rf = json.loads((OUT / "refs.json").read_text())
fj = json.loads((OUT / "fit.json").read_text())
for tr, (isl, osl) in X.LEN.items():
    X.CACHE[f"{X.MODEL}|{X.PREC}|{X.U}|mid|{isl}"] = dict(tok_s=rf[f"{X.U}|{isl}|{osl}"]["reference"])
P = replace(X.L.fitted_params(), tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"])
res = json.loads(X.OP.read_text()) if X.OP.exists() else {}
for tr in X.TR:
    t, meta = X.ref_table(tr, P)
    wd = X.BASE / f"work_b300_ref_{tr}"
    wd.mkdir(parents=True, exist_ok=True)
    p = wd / f"b300ref_{tr}.json"
    p.write_text(json.dumps(t))
    p.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
    d = X.run_cells(res, f"gpu_ref_{tr}", X.module(wd), str(p), meta["c0"], trs=(tr,))
    d.update(meta)
    X.OP.write_text(json.dumps(res, indent=1, default=float))
    print(tr, meta, d.get(f"factor_{tr}"), flush=True)
