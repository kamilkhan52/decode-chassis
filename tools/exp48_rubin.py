"""EXP48: chassis ÷ HGX Rubin NVL8 per four-year $ (preregistered experiments/EXP48_rubin_baseline.md).
Rubin ÷ B300 tokens per server from the step model (model/gpu_step.py HW 'rubin' vs 'b300', GPU fitted parameters, best
layout at 35 tok/s per user; the R1 measured ÷ model factor applies to both and cancels), at 8k / 1k and the 24k windows'
mean lengths; four-year cost = price + kW x PER_KW_4YR; chassis numbers from results/EXP47/applied.json (Qwen3) and
results/EXP45/length_rescore.json (R1). Output results/EXP48/rubin.json.  Run: python3 -B tools/exp48_rubin.py
"""
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from model import gpu_step as G  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from search.evaluator import PER_KW_4YR, GPU_KW  # noqa: E402

B300_PRICE = 425_000.0
BW = {"low": 16.25e12, "mid": 19.2e12, "high": 22.0e12}
PRICE_X = {"low": 1.375, "mid": 1.95, "high": 2.28}
KW = {"low": 18.0, "mid": 20.0, "high": 24.0}
FP8 = {"mid": 12.5e15, "high": 17.5e15}
LENGTHS = {"8k": (8192, 1024), "chat": (2151, 416), "coding": (5836, 796)}
R1_LEN = {"conv": (14006, 352), "tool": (9437, 183)}


def tok(hw, model, prec, isl, osl, P, mtp):
    m = best_at_target(hw, model, prec, isl + osl / 2, isl + osl, 1 / 35.0, P, mtp=mtp)
    return 8 * m["tok_s_gpu"] if m else 0.0, (f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']}" if m else None)


def main():
    P = fitted_params()
    ap = json.loads((ROOT / "results/EXP47/applied.json").read_text())["families"]
    lr = json.loads((ROOT / "results/EXP45/length_rescore.json").read_text())["families"]
    base = dict(G.HW["rubin"])
    out = dict(inputs=dict(bw=BW, price_x=PRICE_X, kw=KW, fp8=FP8, b300_price=B300_PRICE, b300_kw=GPU_KW, per_kw_4yr=PER_KW_4YR),
               tokens={}, designs={})
    c_b300 = B300_PRICE + GPU_KW * PER_KW_4YR
    for bwk, fk in itertools.product(BW, FP8):
        G.HW["rubin"] = dict(base, bw=BW[bwk], fp8=FP8[fk])
        t = {}
        for L, (isl, osl) in LENGTHS.items():
            r, lay_r = tok("rubin", "qwen3_235b", "fp8", isl, osl, P, False)
            b, lay_b = tok("b300", "qwen3_235b", "fp8", isl, osl, P, False)
            t[f"qwen3|{L}"] = dict(rubin=r, b300=b, ratio=r / b, layout_rubin=lay_r, layout_b300=lay_b)
        for L, (isl, osl) in R1_LEN.items():
            r, _ = tok("rubin", "deepseek_v3", "fp4", isl, osl, P, True)
            b, _ = tok("b300", "deepseek_v3", "fp4", isl, osl, P, True)
            t[f"r1|{L}"] = dict(rubin=r, b300=b, ratio=r / b)
        out["tokens"][f"bw_{bwk}|fp8_{fk}"] = t
    G.HW["rubin"] = base
    for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
        rows = {}
        for bwk, fk, pk, kk in itertools.product(BW, FP8, PRICE_X, KW):
            t = out["tokens"][f"bw_{bwk}|fp8_{fk}"]
            c_rubin = B300_PRICE * PRICE_X[pk] + KW[kk] * PER_KW_4YR
            conv = lambda tr: 1.0 / (t[tr]["ratio"] * c_b300 / c_rubin)     # chassis÷Rubin = chassis÷B300 × this
            r1 = lr[fam]["r1"]["length_matched"] * ((conv("r1|conv") * conv("r1|tool")) ** 0.5)
            rows[f"{bwk}|{fk}|{pk}|{kk}"] = dict(qwen3_chat=ap[fam]["bltraceA"]["applied"] * conv("qwen3|chat"),
                                                  qwen3_coding=ap[fam]["blcoder"]["applied"] * conv("qwen3|coding"),
                                                  r1=r1)
        mid = rows["mid|mid|mid|mid"]
        vals = lambda k: [v[k] for v in rows.values()]
        out["designs"][fam] = dict(mid=mid, band={k: [min(vals(k)), max(vals(k))] for k in mid}, rows=rows)
        print(fam, {k: round(v, 3) for k, v in mid.items()}, {k: [round(x, 3) for x in v] for k, v in out["designs"][fam]["band"].items()})
    for k, v in out["tokens"]["bw_mid|fp8_mid"].items():
        print(k, round(v["ratio"], 3), v.get("layout_rubin"), v.get("layout_b300"))
    (ROOT / "results/EXP48").mkdir(exist_ok=True)
    (ROOT / "results/EXP48/rubin.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
