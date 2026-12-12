"""EXP59 step 2b (added after step 2, post hoc): tokens delivered per streamed chunk in InferenceX runs = (inter-token latency /
time per output token) of a run divided by the same ratio of the group's plain runs (which stream one token per chunk). For
speculative runs this reads the accepted tokens per step directly, by concurrency. Disaggregated 8k/1k runs on Blackwell parts.
Output results/EXP59/tokens_per_chunk.json.  Run: python3 -B tools/exp59_tokens_per_chunk.py
"""
import json
import statistics as st
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402


def main():
    G = {}
    for f in sorted(C.RAW.glob("bench_*.json")):
        for x in json.loads(f.read_text()):
            m = x["metrics"]
            if (x["disagg"] and (x["isl"], x["osl"]) == (8192, 1024) and x["hardware"] in ("b200", "b300", "gb200", "gb300")
                    and x["model"] in C.MODEL_KEY and m.get("mean_itl") and m.get("mean_tpot") and m.get("median_itl")):
                g = "|".join((x["hardware"], x["framework"], C.MODEL_KEY[x["model"]], x["precision"]))
                G.setdefault(g, {}).setdefault(x["spec_method"], []).append(
                    dict(tp=x["decode_tp"], conc=x["conc"], mean=m["mean_itl"] / m["mean_tpot"],
                         median=m["median_itl"] / m["median_tpot"], tpot_ms=m["mean_tpot"] * 1e3))
    out = {}
    for g, v in sorted(G.items()):
        if "none" not in v or "mtp" not in v:
            continue
        b_mean, b_med = st.median(r["mean"] for r in v["none"]), st.median(r["median"] for r in v["none"])
        rows = sorted((dict(tp=r["tp"], conc=r["conc"], tpot_ms=r["tpot_ms"], tokens_per_chunk_mean=r["mean"] / b_mean,
                            tokens_per_chunk_median=r["median"] / b_med) for r in v["mtp"]), key=lambda r: r["tpot_ms"])
        half = len(rows) // 2
        out[g] = dict(n=len(rows), fast_half_mean=st.median(r["tokens_per_chunk_mean"] for r in rows[:max(half, 1)]),
                      slow_half_mean=st.median(r["tokens_per_chunk_mean"] for r in rows[half:]),
                      slowest_run_mean=rows[-1]["tokens_per_chunk_mean"], runs=rows)
        print(g, len(rows), round(out[g]["fast_half_mean"], 2), round(out[g]["slow_half_mean"], 2),
              round(out[g]["slowest_run_mean"], 2))
    (ROOT / "results/EXP59/tokens_per_chunk.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
