"""EXP45 arm C: each family's steady Qwen3 ratio (serving term off, v5.7) at other seller's margins × its measured arm C
slowest-group adjustments (24k Bailian windows; held fixed: the replay does not depend on price). Same method as
tools/exp45_margin.py. Output results/EXP45/armC_margin.json.  Run: python3 -B tools/exp45_margin_c.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402
import exp43_analyze as A  # noqa: E402

E.ENERGY_ON_PROVISIONED = True   # exp43_analyze switches the evaluator to v5.6 at import; restore v5.7
E.JOINT_PERIMETER = True
out = {}
for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
    p = ROOT / f"results/EXP45/armC_{fam}.json"
    if not p.exists():
        continue
    row = json.loads(p.read_text())
    adj = {k.split("|")[1]: v["adjustment"] for k, v in row["replay"]["adjustments"].items() if v["qualified"]}
    out[fam] = dict(adjustments=adj, by_margin={})
    for m in (0.0, 0.5, 0.6, 0.65, 0.75):
        def margin(I, m=m):
            I["silicon"]["silicon_margin"]["mid"] = m
        with A.patched(inputs=margin, SERVING_TERM=False):
            r = E.score(dict(row["design"]))
        q = r.get("ratio_qwen3_235b_35")
        out[fam]["by_margin"][str(m)] = dict(steady_qwen3=q, traffic={k: q * v for k, v in adj.items()} if q else None,
                                             price_usd=r.get("price_usd"))
        print(fam, m, q, {k: round(q * v, 3) for k, v in adj.items()} if q else None, r.get("price_usd"), flush=True)
    lo = {}
    for k, v in adj.items():       # break-even margin by linear interpolation between grid points
        ms = sorted((float(m), d["steady_qwen3"] * v) for m, d in out[fam]["by_margin"].items())
        for (m1, y1), (m2, y2) in zip(ms, ms[1:]):
            if y1 >= 1.0 > y2:
                lo[k] = m1 + (y1 - 1.0) / (y1 - y2) * (m2 - m1)
        lo.setdefault(k, ">0.75" if ms[-1][1] >= 1.0 else None)
    out[fam]["break_even_margin"] = lo
(ROOT / "results/EXP45/armC_margin.json").write_text(json.dumps(out, indent=1, default=float))
print(json.dumps({f: v["break_even_margin"] for f, v in out.items()}))
