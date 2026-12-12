"""Phase 7 sensitivity on the length-matched basis (RESUME HERE item 3, 12 Dec): how the real-traffic answer for Qwen3-235B
and Llama-3.1-70B moves with per-user speed and context length. results/PHASE7/sensitivity.json is on the steady 8k basis.

For each EXP44 seed (HBM4, HBM3E per chip, GDDR7 via chiplets) and each Bailian window (chat 2,151 / 416, coding 5,836 / 796
tokens in / out): steady ratio ÷ HGX B300 per four-year $ (evaluator v5.7, serving term off, the hook's basis) at
u = 20, 35, 50, 75 tok/s per user, times that window's applied traffic adjustment measured at 35 tok/s (Qwen3:
results/EXP47/applied.json; Llama: results/EXP49/applied_p90_2000.json). The adjustment is held at its 35 tok/s value
[model × sim; an approximation: no replay at other speeds]. Context: steady ratio only at 2k, 8k, 32k, 64k, 128k in, 1k out,
35 tok/s [model]. Model-only; the B300 side off 8k / 35 is the step model × R1's measured ÷ model factor (evaluator rule).
Private GPU-reference cache as tools/exp45_length_rescore.py. Output results/PHASE7/speed_context.json.
Run: python3 -B tools/phase7_speed_context.py
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402

PRIV = ROOT / "results/PHASE7/speed_context_gpu_cache.json"
shutil.copy(E.CACHE, PRIV)
E.CACHE = PRIV
OUT = ROOT / "results/PHASE7/speed_context.json"
FAMS = ("hbm4", "hbm3e", "gddr7_fanout")
MODELS = {"qwen3": ("qwen3_235b", "fp8"), "llama": ("llama31_70b", "fp8")}
WIN = {"bltraceA": (2151, 416), "blcoder": (5836, 796)}
SPEEDS = (20, 35, 50, 75)
CONTEXTS = (2048, 8192, 32768, 65536, 131072)


def steady(d, model, prec, u, isl, osl):
    E.OSL, E.SERVING_TERM = osl, False
    try:
        r = E.score(d, [(model, prec, u, isl)] if (isl, osl) != (E.ISL, 1024) else [(model, prec, u)])
    except Exception as e:  # noqa: BLE001  (infeasible case: no layout fits)
        return dict(error=f"{type(e).__name__}: {e}"[:200])
    finally:
        E.OSL, E.SERVING_TERM = 1024, True
    k = [k for k in r if k.startswith("ratio_")]
    return r[k[0]] if k else None


def adjustments():
    q = json.loads((ROOT / "results/EXP47/applied.json").read_text())["families"]
    adj = {"qwen3": {f: {tr: q[f][tr]["applied"] / q[f][tr]["steady_length_matched"] for tr in WIN} for f in FAMS}}
    p = ROOT / "results/EXP49/applied_p90_2000.json"
    if p.exists():
        ll = json.loads(p.read_text())["families"]
        adj["llama"] = {f: {tr: (ll[f][tr]["applied"] / ll[f][tr]["steady"] if ll[f][tr]["qualified"] else None)
                            for tr in WIN} for f in FAMS}
    return adj


def main():
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    adj = adjustments()
    out["adjustment_at_35"] = adj
    for fam in FAMS:
        d = E.validate(json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["design"])
        f = out.setdefault(fam, {})
        for mk, (model, prec) in MODELS.items():
            m = f.setdefault(mk, {})
            for tr, (isl, osl) in WIN.items():
                for u in SPEEDS:
                    k = f"{tr}|u{u}"
                    if k not in m:
                        s = steady(d, model, prec, u, isl, osl)
                        a = (adj.get(mk, {}).get(fam) or {}).get(tr)
                        m[k] = dict(steady=s, adjustment_at_35=a,
                                    traffic=(s * a if isinstance(s, float) and a else None))
                        OUT.write_text(json.dumps(out, indent=1))
                        print(fam, mk, k, m[k], flush=True)
            for c in CONTEXTS:
                k = f"ctx{c // 1024}k|u35"
                if k not in m:
                    m[k] = dict(steady=steady(d, model, prec, 35, c, 1024))
                    OUT.write_text(json.dumps(out, indent=1))
                    print(fam, mk, k, m[k], flush=True)


if __name__ == "__main__":
    main()
