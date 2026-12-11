"""EXP43 addendum A: AISim serving check with layout re-pick for each route's best design (and the robust variant).
Run without `nice` (AISim's worker renices itself). Appends to results/EXP43/hook.json as each design finishes;
a rerun skips designs already there. Usage: python3 -B tools/exp43_hook.py [route ...]"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from g5_hook_watch import hook  # noqa: E402
from search import evaluator as _E  # noqa: E402
_E.ENERGY_ON_PROVISIONED = False  # EXP43 ran on v5.6: chassis energy at its mid-input draw (v5.7 moved it to provisioned power)
_E.JOINT_PERIMETER = False  # EXP43 ran on v5.6

A = json.loads((ROOT / "results" / "EXP43" / "analysis.json").read_text())
OUT = ROOT / "results" / "EXP43" / "hook.json"
res = json.loads(OUT.read_text()) if OUT.exists() else {}
todo = [(r, A["routes"][r]["design"]) for r in (sys.argv[1:] or ("hbm3e", "gddr7_fanout", "hbm4"))]
todo += [(f"{r}_robust", A["routes_robust"][r]["design"]) for r, _ in list(todo) if r in A.get("routes_robust", {})
         and A["routes_robust"][r]["design"] != A["routes"][r]["design"]]
for name, d in todo:
    if name in res and "corrected" in res[name]:
        continue
    t0 = time.time()
    try:
        h = hook(json.loads(json.dumps(d)), include_layout_rows=True)
    except (Exception, SystemExit) as e:  # noqa: BLE001
        h = dict(error=f"{type(e).__name__}: {e}"[:400])
    res[name] = dict(design=d, seconds=round(time.time() - t0, 1), **h)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(name, {k: v for k, v in res[name].items() if k not in ("layouts", "design")}, flush=True)
