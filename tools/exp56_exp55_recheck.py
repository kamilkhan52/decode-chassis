"""EXP56 secondary: EXP55's in-range Qwen3.5 factor with drafts (alpha 0.6), recomputed with qwen35_397b in the MoE layouts.
Frontiers pool plain + MTP runs (as EXP55), measured lengths; read only in range (strict). Output results/EXP56/exp55_recheck.json"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
from exp55_qwen_factor import frontier, ALPHA  # noqa: E402  (sets lengths to measured)
from run_exp02 import interp_frontier, ISL, OSL  # noqa: E402
from exp56_qwen35_hygiene import old_layouts, NEW_LAYOUTS  # noqa: E402

pts = C.load_points("none") + C.load_points("mtp")
GB.MTP_MODELS = set(GB.MTP_MODELS) | {"qwen35_397b"}
P0 = GB.fitted_params()
out = {}
for hw, mk, prec in [("b300", "deepseek_v3", "fp4"), ("gb300", "deepseek_v3", "fp4"), ("gb300", "qwen35_397b", "fp4"),
                     ("gb300", "qwen35_397b", "fp8")]:
    fr, n = frontier(pts, hw, mk, prec)
    P = replace(P0, mtp_alpha=ALPHA[mk])
    row = dict(slowest=fr[0][0], n=n)
    for u in sorted({35, 50, round(fr[0][0], 1), 75}):
        meas = interp_frontier(fr, u, strict=True)
        r = {}
        for name, lay in (("old", old_layouts), ("new", NEW_LAYOUTS)):
            GB.layouts = lay
            m = GB.best_at_target(hw, mk, prec, ISL + OSL / 2, ISL + OSL, 1 / u, P, mtp=True)
            GB.layouts = NEW_LAYOUTS
            mod = 8 * m["tok_s_gpu"] if m else 0.0
            r[name] = dict(model=mod, factor=meas / mod if (meas and mod) else None,
                           layout=f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} d={m['draft']}" if m else "")
        row[str(u)] = dict(measured=meas, **r)
    out[f"{hw}|{mk}|{prec}"] = row
    print(hw, mk, prec, "slowest", round(fr[0][0], 1), {u: (v["old"]["factor"] and round(v["old"]["factor"], 3),
          v["new"]["factor"] and round(v["new"]["factor"], 3), v["new"]["layout"]) for u, v in row.items() if isinstance(v, dict)})
(ROOT / "results/EXP56/exp55_recheck.json").write_text(json.dumps(out, indent=1))
