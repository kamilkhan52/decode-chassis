"""EXP43 addendum A, extra replays (added 03:17 after the first five): (1) route G's best design under AMD Navi 31's
as-built chiplet edge (3.05 mm per device), scored and replayed with that input; (2) HBM4 again with a traceback (its
first replay failed with KeyError 'p90_tpot_ms'). Appends to results/EXP43/hook.json. Run without nice."""
import json
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from g5_hook_watch import hook  # noqa: E402
from search import evaluator as _E  # noqa: E402
_E.ENERGY_ON_PROVISIONED = False  # EXP43 ran on v5.6: chassis energy at its mid-input draw (v5.7 moved it to provisioned power)
_E.JOINT_PERIMETER = False  # EXP43 ran on v5.6
from exp43_analyze import patched  # noqa: E402

A = json.loads((ROOT / "results" / "EXP43" / "analysis.json").read_text())
OUT = ROOT / "results" / "EXP43" / "hook.json"
res = json.loads(OUT.read_text())


def navi(I):
    M = I["memory"]["gddr7_fanout"]
    M["shoreline_mm"]["mid"] = M["shoreline_mm"]["high"]


d = A["routes"]["gddr7_fanout"]["best_with_chiplet_edge_as_navi31"]["design"]
try:
    with patched(inputs=navi):
        h = hook(json.loads(json.dumps(d)), include_layout_rows=True)
except (Exception, SystemExit) as e:  # noqa: BLE001
    h = dict(error=f"{type(e).__name__}: {e}"[:400], traceback=traceback.format_exc()[-1500:])
res["gddr7_fanout_edge_as_navi31"] = dict(design=d, **h)
OUT.write_text(json.dumps(res, indent=1, default=str))
print("navi", {k: v for k, v in h.items() if k != "layouts"}, flush=True)
try:
    h = hook(json.loads(json.dumps(A["routes"]["hbm4"]["design"])), include_layout_rows=True)
except (Exception, SystemExit) as e:  # noqa: BLE001
    h = dict(error=f"{type(e).__name__}: {e}"[:400], traceback=traceback.format_exc()[-2500:])
res["hbm4"] = dict(design=A["routes"]["hbm4"]["design"], **h)
OUT.write_text(json.dumps(res, indent=1, default=str))
print("hbm4", {k: v for k, v in h.items() if k != "layouts"}, flush=True)
