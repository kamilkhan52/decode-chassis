"""EXP69: held-out re-scoring of a design under the v5.8 speculation objective. Never called by the search.

Sets (each a combined score, chassis / HGX B300 per four-year dollar):
  alpha_low / alpha_high / alpha_top: Qwen3 and Llama acceptance (0.5, 0.6) / (0.7, 0.8) / (0.8, 0.8) on both sides, search cases;
  bailian_chat / bailian_coding: Qwen3 and Llama at the Bailian window lengths (2,151 / 416 and 5,836 / 796);
  speed_50: Qwen3 and Llama at 50 tok/s per user;
  and the v5.7 held-out sets of search.evaluator.heldout (other workloads and speeds, price vectors, launch-day attention,
  all inputs favourable / unfavourable), with drafts on where the set uses the search cases.
heldout_mean = geometric mean of the sets' combined scores (zeros floor at 1e-6).
retention(design, reference design) = (heldout_mean / search score) of the design / the same of the reference.
Run: python3 -B tools/exp69_heldout.py design.json [reference.json]     (JSON files holding a design dict)
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402

ALPHA_SETS = {"alpha_low": {"qwen3_235b": 0.5, "llama31_70b": 0.6}, "alpha_high": {"qwen3_235b": 0.7, "llama31_70b": 0.8},
              "alpha_top": {"qwen3_235b": 0.8, "llama31_70b": 0.8}}
BAILIAN = {"bailian_chat": (2151, 416), "bailian_coding": (5836, 796)}


def heldout(d: dict) -> dict:
    d = E.validate(dict(d))
    old_alpha, old_osl = E.SPEC_ALPHA, E.OSL
    out = {}
    try:
        E.enable_spec()
        out["search"] = E.score(d)
        for name, a in ALPHA_SETS.items():
            E.enable_spec(a)
            out[name] = E.score(d)
        E.enable_spec()
        for name, (isl, osl) in BAILIAN.items():
            E.OSL = osl
            out[name] = E.score(d, [("qwen3_235b", "fp8", 35, isl), ("llama31_70b", "fp8", 35, isl)])
        E.OSL = old_osl
        out["speed_50"] = E.score(d, [("qwen3_235b", "fp8", 50), ("llama31_70b", "fp8", 50)])
        out.update(E.heldout(d))
    finally:
        E.SPEC_ALPHA, E.OSL = old_alpha, old_osl
    sets = [k for k in out if k != "search"]
    logs = [math.log(max(out[k].get("combined_score", 0.0), 1e-6)) for k in sets]
    return dict(search_score=out["search"]["combined_score"], heldout_mean=round(math.exp(sum(logs) / len(logs)), 4),
                sets={k: out[k].get("combined_score", 0.0) for k in sets},
                ratios={k: {x[6:]: v for x, v in out[k].items() if x.startswith("ratio_")} for k in out},
                errors={k: out[k]["error"] for k in out if out[k].get("error")})


def retention(h: dict, ref: dict) -> float:
    return (h["heldout_mean"] / h["search_score"]) / (ref["heldout_mean"] / ref["search_score"])


if __name__ == "__main__":
    h = heldout(json.loads(Path(sys.argv[1]).read_text()))
    if len(sys.argv) > 2:
        h["retention"] = round(retention(h, heldout(json.loads(Path(sys.argv[2]).read_text()))), 4)
    print(json.dumps(h, indent=1))
