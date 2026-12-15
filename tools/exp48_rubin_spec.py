"""EXP48 addendum (15 Dec): chassis ÷ HGX Rubin NVL8 on Qwen3 with drafts on both sides (acceptance 0.6).
Run: python3 -B tools/exp48_rubin_spec.py  ->  results/EXP48/rubin_spec.json"""
import itertools, json, sys
from dataclasses import replace
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from model import gpu_step as G
import model.gpu_baseline as GB
from model.gpu_baseline import best_at_target, fitted_params
from search.evaluator import PER_KW_4YR, GPU_KW
from exp48_rubin import B300_PRICE, BW, PRICE_X, KW, FP8

LENGTHS = {"chat": (2151, 416), "coding": (5836, 796)}
CAP = {"250": 250e9, "268": 268e9, "288": 288e9}   # review 15 Dec: with drafts Rubin is capacity-bound; band over usable HBM
AL = 0.6
P = replace(fitted_params(), mtp_alpha=AL)


def tok(hw, isl, osl):
    GB.MTP_MODELS = set(GB.MTP_MODELS) | {"qwen3_235b"}
    m = best_at_target(hw, "qwen3_235b", "fp8", isl + osl / 2, isl + osl, 1 / 35.0, P, mtp=True)
    GB.MTP_MODELS = set(GB.MTP_MODELS) - {"qwen3_235b"}
    m0 = best_at_target(hw, "qwen3_235b", "fp8", isl + osl / 2, isl + osl, 1 / 35.0, replace(P, mtp_alpha=0.0), mtp=True)
    s = 8 * m["tok_s_gpu"] if m else 0.0
    n = 8 * m0["tok_s_gpu"] if m0 else 0.0
    lay = f"tp{m['tp']} ep{m['ep']} d={m['draft']}" if m else None
    return max(s, n), dict(spec=s, nospec=n, layout=lay)


def main():
    ap = json.loads((ROOT / "results/EXP57/applied.json").read_text())["families"]
    base = dict(G.HW["rubin"])
    c_b300 = B300_PRICE + GPU_KW * PER_KW_4YR
    out = dict(alpha=AL, tokens={}, designs={})
    b = {L: tok("b300", *v) for L, v in LENGTHS.items()}
    for bwk, fk, ck in itertools.product(BW, FP8, CAP):
        G.HW["rubin"] = dict(base, bw=BW[bwk], fp8=FP8[fk], cap=CAP[ck])
        t = {}
        for L, v in LENGTHS.items():
            r = tok("rubin", *v)
            t[L] = dict(rubin=r[0], b300=b[L][0], ratio=r[0] / b[L][0], rubin_detail=r[1], b300_detail=b[L][1])
        out["tokens"][f"bw_{bwk}|fp8_{fk}" + ("" if ck == "250" else f"|cap_{ck}")] = t
    G.HW["rubin"] = base
    for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
        rows = {}
        for bwk, fk, ck, pk, kk in itertools.product(BW, FP8, CAP, PRICE_X, KW):
            t = out["tokens"][f"bw_{bwk}|fp8_{fk}" + ("" if ck == "250" else f"|cap_{ck}")]
            c_r = B300_PRICE * PRICE_X[pk] + KW[kk] * PER_KW_4YR
            conv = lambda L: c_r / (t[L]["ratio"] * c_b300)
            rows[f"{bwk}|{fk}|{ck}|{pk}|{kk}"] = {f"{L}_{ref}": ap[fam][tr][ref] * conv(L)
                                              for L, tr in (("chat", "bltraceA"), ("coding", "blcoder"))
                                              for ref in ("primary", "gpu_favourable_r1")}
        mid = rows["mid|mid|250|mid|mid"]
        caps = {c: rows[f"mid|mid|{c}|mid|mid"] for c in CAP}
        out["designs"][fam] = dict(mid=mid, mid_by_cap=caps, band={k: [min(r[k] for r in rows.values()), max(r[k] for r in rows.values())] for k in mid})
        print(fam, "by cap", {c: {k: round(v, 3) for k, v in r.items()} for c, r in caps.items()})
        print(fam, {k: round(v, 3) for k, v in mid.items()}, {k: [round(x, 3) for x in v] for k, v in out["designs"][fam]["band"].items()})
    for c in ("268", "288"):
        print("cap", c, {L: round(v["ratio"], 3) for L, v in out["tokens"][f"bw_mid|fp8_mid|cap_{c}"].items()})
    for L, v in out["tokens"]["bw_mid|fp8_mid"].items():
        print(L, "rubin/b300", round(v["ratio"], 3), v["rubin_detail"], v["b300_detail"])
    old = json.loads((ROOT / "results/EXP48/rubin.json").read_text())["tokens"]["bw_mid|fp8_mid"]
    print("no-draft ratio (EXP48):", {L: round(old[f"qwen3|{L}"]["ratio"], 3) for L in LENGTHS})
    (ROOT / "results/EXP48/rubin_spec.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
