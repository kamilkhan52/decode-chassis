"""EXP45 review check: HBM3E Qwen3-235B ratio (serving term off, v5.7) at other seller's margins, times the measured
slowest-group adjustments of EXP45 (held fixed: the replay does not depend on price). Writes results/EXP45/review_margin.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from search import evaluator as E  # noqa: E402
import exp43_analyze as A  # noqa: E402

E.ENERGY_ON_PROVISIONED = True   # exp43_analyze switches the evaluator to v5.6 at import; restore v5.7
E.JOINT_PERIMETER = True

# 23:30 12-11: exact adjustments from the arm files (the first version used values rounded to 3 decimals: 1.0249 vs 1.0252)
_A = json.load(open(ROOT / "results/EXP45/hbm3e.json"))["replay"]["adjustments"]
_B = json.load(open(ROOT / "results/EXP45/armB_hbm3e.json"))["replay"]["adjustments"]
ADJ = {"mooncake_chat": _A["slowest|conv"]["adjustment"], "bailian_chat_8k_unqualified": _B["slowest|bltraceA"]["adjustment"],
       "mooncake_tools_unqualified": _A["slowest|tool"]["adjustment"], "bailian_coding_8k": _B["slowest|blcoder"]["adjustment"]}
out = {}
for fam in ("hbm3e", "gddr7_fanout"):
    row = json.load(open(ROOT / f"results/EXP45/armB_{fam}.json"))
    d = row["design"]
    out[fam] = {}
    for m in (0.0, 0.5, 0.6, 0.65, 0.75):
        def margin(I, m=m):
            I["silicon"]["silicon_margin"]["mid"] = m
        with A.patched(inputs=margin, SERVING_TERM=False):
            r = E.score(dict(d))
        q, r1 = r.get("ratio_qwen3_235b_35"), r.get("ratio_r1_35")
        out[fam][str(m)] = dict(steady_qwen3=q, steady_r1=r1, traffic={k: q * v for k, v in ADJ.items()} if fam == "hbm3e" and q else None)
        print(fam, m, q, r1, flush=True)
json.dump(dict(note="seller's margin applies to the compute chip and in-package memory alike (inputs silicon_margin mid)",
               adjustments_hbm3e=ADJ, by_family=out), open(ROOT / "results/EXP45/review_margin.json", "w"), indent=1)
