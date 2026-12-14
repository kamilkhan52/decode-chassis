"""EXP69 Amendment 4 (13 Dec 04:45 PT): AISim replay of the robust HBM3E leaders (330 FLOP/byte; torus first, then full mesh)
by EXP54 part B's method, unchanged except the designs and the proxy: proxy = the design's v5.8 Qwen3 ratio (speculation on
both sides, GPU-favourable reference); applied = proxy x (design traffic factor / HBM4 seed's factor, EXP51 cells).
The 'applied_r1_bound' field equals applied_primary here (v5.8 ratio has no separate R1-factor bound). Not under nice (AISim).
CORRECTION (EXP70, 13 Dec 23:18 PT): the raw v5.8 ratio carries no traffic adjustment, so dividing by the HBM4 seed's factor is
wrong; the "applied" fields in replay.json are superseded by results/EXP70/analysis.json (re-based on the B300's factors).
Run: python3 -B tools/exp69_replay.py      Output: results/EXP69/replay.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp54_partB as B  # noqa: E402
from search import evaluator as E  # noqa: E402

OUT = ROOT / "results" / "EXP69"
L = json.loads((OUT / "leaders.json").read_text())
DESIGNS = {"hbm3e_torus9_330": dict(L["hbm3e_torus"], flop_per_byte=330.0),
           "hbm3e_mesh8_330": dict(L["hbm3e_mesh"], flop_per_byte=330.0)}


def proxies():
    E.enable_spec()
    out = {}
    for k, d in DESIGNS.items():
        r = E.score(E.validate(dict(d)))
        q = r["ratio_qwen3_235b_35"]
        out[k] = {tr: dict(v58_score=r["combined_score"], proxy_r1=q, proxy_primary=q) for tr in ("bltraceA", "blcoder")}
    return out


if __name__ == "__main__":
    B.OUT = OUT
    B.DESIGNS = DESIGNS
    B.proxies = proxies
    _res = OUT / "partB.json"
    B.main()                     # writes OUT/partB.json incrementally (resumable)
    if _res.exists():
        _res.rename(OUT / "replay.json")
