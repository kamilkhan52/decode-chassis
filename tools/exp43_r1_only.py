"""EXP43 addendum B (adversarial review finding 1): the hook's "corrected" score multiplies the four-workload steady score
(serving term off) by a replay factor measured on DeepSeek-R1 traces only. This writes the R1-only real-traffic number
(R1 steady ratio with serving term off x the same best-layout factor) beside the blend for every replayed design.
Output: results/EXP43/r1_only.json [model x sim]. Run: python3 -B tools/exp43_r1_only.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402
E.ENERGY_ON_PROVISIONED = False  # EXP43 ran on v5.6: chassis energy at its mid-input draw (v5.7 moved it to provisioned power)
E.JOINT_PERIMETER = False  # EXP43 ran on v5.6 (v5.7 adds the joint HBM + SerDes perimeter rule)
from exp43_analyze import patched  # noqa: E402

H = json.loads((ROOT / "results" / "EXP43" / "hook.json").read_text())


def navi(I):
    M = I["memory"]["gddr7_fanout"]
    M["shoreline_mm"]["mid"] = M["shoreline_mm"]["high"]


out = {}
for k, v in H.items():
    if "corrected" not in v:
        continue
    E.SERVING_TERM = False
    try:
        if k == "gddr7_fanout_edge_as_navi31":
            with patched(inputs=navi):
                r = E.score(json.loads(json.dumps(v["design"])))
        else:
            r = E.score(json.loads(json.dumps(v["design"])))
    finally:
        E.SERVING_TERM = True
    r1 = r["ratio_deepseek_v3_35"]
    out[k] = dict(blend_corrected=v["corrected"], v53_four_workloads=v["v53"], best_factor=v["best_factor"],
                  r1_steady_serving_off=round(r1, 4), r1_real_traffic=round(r1 * v["best_factor"], 4))
    print(k, out[k], flush=True)
(ROOT / "results" / "EXP43" / "r1_only.json").write_text(json.dumps(out, indent=1))
