"""EXP40 addendum (c): AISim replay of the EXP37 custom-memory folded torus (preregistered in the EXP40 note).
Run without `nice` (AISim's worker renices itself). Output: results/EXP40/custom_torus_hook.json"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from g5_hook_watch import hook  # noqa: E402

a = json.loads((ROOT / "results" / "EXP37" / "analysis.json").read_text())
d = dict(a["custom_dram"]["torus2d"]["design"], fabric="torus2d")
out = ROOT / "results" / "EXP40" / "custom_torus_hook.json"
try:
    h = hook(d, include_layout_rows=True)
except (Exception, SystemExit) as e:
    h = dict(error=f"{type(e).__name__}: {e}")
res = dict(design=d, switched_hook_v54=0.4831, switched_hook_v55_scaled=0.454, gate_value=round(0.95 * 0.454, 4), **h)
if "corrected" in h:
    res["ratio_to_switched_v55"] = round(h["corrected"] / 0.454, 4)
    res["passes_gate"] = h["corrected"] >= 0.95 * 0.454
out.write_text(json.dumps(res, indent=1, default=str))
print({k: v for k, v in res.items() if k != "layouts"}, flush=True)
