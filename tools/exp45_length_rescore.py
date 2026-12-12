"""Review finding 1 (Fable review 2026-12-12, results/EXP45/review_hbm4_fable_2026-12-12.md): every real-traffic number so far
multiplies a steady ratio at 8k in / 1k out by a traffic adjustment measured on traces with much shorter mean lengths. This
re-scores the steady ratio (evaluator v5.7, serving term off, the hook's basis) at each trace's own mean input and output
lengths and combines it with that trace's adjustment.
  Qwen3-235B: length-matched = steady(trace means) × the trace's measured slowest-group adjustment (EXP45 arms A, B, C).
  DeepSeek-R1: the EXP44 hook re-picked layouts, so the per-trace split is not kept; length-matched = corrected_r1 × the
  geometric mean over the two Mooncake traces of steady(trace means) ÷ steady(8k / 1k) [model × sim; an approximation].
The B300 side off 8k is the step model × R1's measured ÷ model factor at 8k (evaluator rule), as everywhere off 8k.
The evaluator's GPU-reference cache is redirected to a private copy (its key has no output length).
Output: results/EXP45/length_rescore.json.  Run: python3 -B tools/exp45_length_rescore.py
"""
import json
import math
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402

PRIV = ROOT / "results/EXP45/length_rescore_gpu_cache.json"
shutil.copy(E.CACHE, PRIV)
E.CACHE = PRIV
HOME = Path.home()
TRACES = {"conv": HOME / "vidur-rl-aisim/data/Conv_0_2000_s4.8.jsonl", "tool": HOME / "vidur-rl-aisim/data/Tool_4000_2000_s4.0.jsonl",
          "bltraceA_8k": ROOT / "results/EXP20/bailian_extended/traces/traceA_0_8000.jsonl",
          "blcoder_8k": ROOT / "results/EXP20/bailian_extended/traces/coder_0_8000.jsonl",
          "bltraceA_24k": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
          "blcoder_24k": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
FAMS = ("hbm4", "hbm3e", "gddr7_fanout")


def means(p):
    n = si = so = 0
    for line in p.read_text().splitlines():
        r = json.loads(line)
        n, si, so = n + 1, si + r["input_length"], so + r["output_length"]
    return round(si / n), round(so / n)


def steady(d, model, prec, isl, osl):
    E.OSL = osl
    E.SERVING_TERM = False
    try:
        r = E.score(d, [(model, prec, 35, isl)] if isl != E.ISL or osl != 1024 else [(model, prec, 35)])
    finally:
        E.OSL, E.SERVING_TERM = 1024, True
    k = [k for k in r if k.startswith("ratio_")]
    return r[k[0]] if k else None


def main():
    L = {k: means(p) for k, p in TRACES.items()}
    out = dict(trace_means=L, families={})
    carry = json.loads((ROOT / "results/PHASE7/rack_carryover.json").read_text())["designs"]
    for fam in FAMS:
        d = E.validate(json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["design"])
        f = dict(qwen3={}, r1={})
        s8 = steady(d, "qwen3_235b", "fp8", 8192, 1024)
        f["qwen3"]["steady_8k"] = s8
        for arm, pre, trs in (("A", "", ("conv", "tool")), ("B", "armB_", ("bltraceA", "blcoder")), ("C", "armC_", ("bltraceA", "blcoder"))):
            row = json.loads((ROOT / f"results/EXP45/{pre}{fam}.json").read_text())
            for tr in trs:
                a = row["replay"]["adjustments"].get(f"slowest|{tr}")
                key = tr if arm == "A" else f"{tr}_{'8k' if arm == 'B' else '24k'}"
                isl, osl = L[key]
                s = steady(d, "qwen3_235b", "fp8", isl, osl)
                f["qwen3"][f"{arm}|{tr}"] = dict(isl=isl, osl=osl, steady=s, adjustment=a["adjustment"] if a else None,
                                                 qualified=a["qualified"] if a else False,
                                                 length_matched=s * a["adjustment"] if (a and a["adjustment"] and s) else None,
                                                 at_8k=s8 * a["adjustment"] if (a and a["adjustment"]) else None)
        r8 = steady(d, "deepseek_v3", "fp4", 8192, 1024)
        lf = {}
        for tr in ("conv", "tool"):
            isl, osl = L[tr]
            s = steady(d, "deepseek_v3", "fp4", isl, osl)
            lf[tr] = dict(isl=isl, osl=osl, steady=s, length_factor=s / r8 if (s and r8) else None)
        g = math.exp(sum(math.log(v["length_factor"]) for v in lf.values()) / 2)
        f["r1"] = dict(steady_8k=r8, traces=lf, length_factor=g, corrected_r1=carry[fam]["over_b300_r1_traffic"],
                       length_matched=carry[fam]["over_b300_r1_traffic"] * g)
        out["families"][fam] = f
        print(fam, json.dumps({k: (round(v["length_matched"], 3) if isinstance(v, dict) and v.get("length_matched") else None)
                               for k, v in f["qwen3"].items() if k != "steady_8k"}), "R1", round(f["r1"]["length_matched"], 3),
              "R1 length factor", round(g, 3), flush=True)
    (ROOT / "results/EXP45/length_rescore.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
