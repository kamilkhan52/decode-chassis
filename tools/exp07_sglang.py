"""EXP07 follow-up B2 analysis: R_sgl = t_best (main run, FlashMLA included) / t_sglang over the 16 headline cells."""
import json, pathlib, statistics as st, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from exp07_analyze import interp
G = ROOT / "results" / "EXP07" / "gpu"
part_a = json.loads((ROOT / "results" / "EXP07" / "eta" / "summary.json").read_text())
out = {}
for d in sorted(G.iterdir()):
    f = d / "cases_sglang.jsonl"
    if not f.exists():
        continue
    main = [json.loads(x) for x in (d / "cases.jsonl").read_text().splitlines()]
    best = {}
    for r in main:
        if "t_us" in r and r["ctx"] == 8192:
            k = (r["B"], r["sq"]); best[k] = min(best.get(k, 1e18), r["t_us"])
    rows = [json.loads(x) for x in f.read_text().splitlines()]
    R = {(r["B"], r["sq"]): best[(r["B"], r["sq"])] / r["t_us"] for r in rows if "t_us" in r}
    plain = {}
    for r in main:
        if r.get("kernel") == "triton_generic" and r["ctx"] == 8192 and "t_us" in r and (r["B"], r["sq"]) in R:
            plain[(r["B"], r["sq"])] = r["t_us"]
    rs = st.median(R.values())
    out[d.name] = dict(n=len(R), R_sgl=round(rs, 3), R_sgl_q1=round(st.median(v for k, v in R.items() if k[1] == 1), 3),
                       R_sgl_chassis=round(st.median(v for k, v in R.items() if k[0] in (32, 64)), 3),
                       sglang_vs_ours=round(st.median(plain[k] / next(r["t_us"] for r in rows if (r["B"], r["sq"]) == k)
                                                      for k in plain), 3),
                       eta=round(rs * 0.318, 4),
                       per_usd_gpu_equal=interp(part_a, "gpu_equal_overheads", rs * 0.318),
                       per_usd_reference=interp(part_a, "reference", rs * 0.318))
(ROOT / "results" / "EXP07" / "sglang_followup.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
