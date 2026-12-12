"""EXP46 length-matched scores (review finding 1 of EXP45, applied from the start): Llama-3.1-70B FP8 steady ratio
(evaluator v5.7, serving term off) at each 24k Bailian window's own mean lengths × that window's measured adjustment.
Private GPU-reference cache as in tools/exp45_length_rescore.py. Output results/EXP46/length_rescore.json.
Run: python3 -B tools/exp46_length.py
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402

PRIV = ROOT / "results/EXP46/length_gpu_cache.json"
shutil.copy(E.CACHE, PRIV)
E.CACHE = PRIV
MEANS = json.loads((ROOT / "results/EXP45/length_rescore.json").read_text())["trace_means"]


def steady(d, isl, osl):
    E.OSL, E.SERVING_TERM = osl, False
    try:
        r = E.score(d, [("llama31_70b", "fp8", 35, isl)] if (isl, osl) != (8192, 1024) else [("llama31_70b", "fp8", 35)])
    finally:
        E.OSL, E.SERVING_TERM = 1024, True
    k = [k for k in r if k.startswith("ratio_llama31_70b_35")]     # off-8k keys carry a length suffix (_2k, _5k)
    return r[k[0]] if k else None


out = dict(trace_means={k: MEANS[f"{k}_24k"] for k in ("bltraceA", "blcoder")}, families={})
for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
    p = ROOT / f"results/EXP46/{fam}.json"
    if not p.exists():
        continue
    row = json.loads(p.read_text())
    if not row.get("replay"):
        continue
    d = E.validate(row["design"])
    f = dict(steady_8k=steady(d, 8192, 1024))
    for tr in ("bltraceA", "blcoder"):
        a = row["replay"]["adjustments"][f"slowest|{tr}"]
        isl, osl = MEANS[f"{tr}_24k"]
        s = steady(d, isl, osl)
        f[tr] = dict(isl=isl, osl=osl, steady=s, adjustment=a["adjustment"], qualified=a["qualified"],
                     length_matched=s * a["adjustment"] if (s and a["adjustment"]) else None)
    out["families"][fam] = f
    print(fam, round(f["steady_8k"], 3), {tr: (round(f[tr]["steady"], 3), round(f[tr]["length_matched"] or 0, 3), f[tr]["qualified"]) for tr in ("bltraceA", "blcoder")}, flush=True)
(ROOT / "results/EXP46/length_rescore.json").write_text(json.dumps(out, indent=1))
