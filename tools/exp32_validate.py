#!/usr/bin/env python3
"""EXP32 validation: does the zero-parameter busiest-group term reproduce EXP31's 24 AISim layout points?

pred(L, trace) = tokens/s of layout L with the term (cv = the trace's measured context spread) at the trace's mean lengths
               ÷ tokens/s of the evaluator's layout without the term at the same lengths.
Gate (preregistered): every point within ±20% of AISim, and each design's best-layout factor within ±10%.
Fallback: one multiplier k on cv, leave-one-design-out.
Usage: nice python3 -B tools/exp32_validate.py   -> results/EXP32/validation.json
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from search import evaluator as E  # noqa: E402
from search import fidelity as F  # noqa: E402
from fidelity_run import seeds, write  # noqa: E402

OUT = ROOT / "results" / "EXP32"
TRACE_MEANS = {}            # trace -> (isl, osl, cv), computed from the trace files as AISim's synthetic control does


def trace_stats():
    sys.path.insert(0, str(ROOT / "tools"))
    import exp13_replay as rp
    for tr in F.SERVING["traces"]:
        R = [json.loads(x) for x in rp.TRACES[tr].read_text().splitlines()]
        isl = int(round(sum(r["input_length"] for r in R) / len(R)))
        osl = int(round(sum(r["output_length"] for r in R) / len(R)))
        c = [r["input_length"] + r["output_length"] / 2 for r in R]
        mu = sum(c) / len(c)
        cv = math.sqrt(sum((x - mu) ** 2 for x in c) / len(c)) / mu
        TRACE_MEANS[tr] = (isl, osl, cv)


def tok_s(b, I, L, isl, osl, cv):
    import model.chassis as C
    from model.gpu_step import step_time, max_batch
    from dataclasses import replace
    S = F.SERVING
    _, tau, cf, em = E.SETTING
    P = replace(C.chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I), skew_cv=cv)
    dev, n = b["device"], b["design"].chips
    gw, ep, dp = L["width"], L["ep"], L["dpattn"]
    a = L["attn_tp"] if dp else None
    ctx, target = isl + osl / 2, 1 / S["u"]
    bmax = max_batch(dev, S["model"], S["prec"], gw, dp, isl + osl, pp=1, attn_tp=a)

    def t(B):
        s = step_time(dev, S["model"], S["prec"], gw, ep, dp, B, ctx, P, attn_tp=a)
        return s.t_step + C.skew_extra(s.t_attn, gw, dp, a, B, cv)
    if bmax < 1 or t(1) > target:
        return 0.0
    lo, hi = 1.0, float(bmax)
    if t(hi) <= target:
        lo = hi
    else:
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if t(mid) <= target else (lo, mid)
    return (n // gw) * lo / t(lo)


def parse(tag):
    w, ep, at = tag.split("_")
    return dict(width=int(w[1:]), ep=int(ep[2:]), dpattn=at.startswith("dp"), attn_tp=int(at[2:]))


def predictions(k=1.0):
    lay = json.loads((ROOT / "results/EXP31/layouts.json").read_text())
    pts = []
    for name, d in seeds().items():
        v = E.validate(d)
        b, I = E.build_design(v, "mid")
        rows = lay[name]["rows"]
        chosen = parse(rows[0]["layout"])           # first row = the evaluator's own layout (steady_rel 1.0)
        assert rows[0]["steady_rel"] == 1.0
        for r in rows:
            L = parse(r["layout"])
            for tr, x in r["traces"].items():
                isl, osl, cv = TRACE_MEANS[tr]
                base = tok_s(b, I, chosen, isl, osl, 0.0)
                pred = tok_s(b, I, L, isl, osl, k * cv) / base
                pts.append(dict(design=name, layout=r["layout"], trace=tr, aisim=x["factor"], pred=pred,
                                err=pred / x["factor"] - 1, qualified=x["qualified"]))
    return pts


def best_layout(pts, key):
    out = {}
    for name in {p["design"] for p in pts}:
        by = {}
        for p in pts:
            if p["design"] == name:
                by.setdefault(p["layout"], []).append(p[key])
        out[name] = max(math.exp(sum(map(math.log, v)) / len(v)) for v in by.values())
    return out


def gate(pts):
    ok_pts = all(abs(p["err"]) <= 0.20 for p in pts)
    ba, bp = best_layout(pts, "aisim"), best_layout(pts, "pred")
    best = {n: dict(aisim=ba[n], pred=bp[n], err=bp[n] / ba[n] - 1) for n in ba}
    ok_best = all(abs(b["err"]) <= 0.10 for b in best.values())
    return dict(points_within_20=sum(abs(p["err"]) <= 0.20 for p in pts), n=len(pts), all_points_ok=ok_pts,
                best=best, best_ok=ok_best, passed=ok_pts and ok_best,
                median_abs_err=sorted(abs(p["err"]) for p in pts)[len(pts) // 2])


def fit_k(pts_by_k, designs):
    """k minimising squared log error over the given designs' points (grid search)."""
    best = None
    for k, pts in pts_by_k.items():
        e = sum(math.log(p["pred"] / p["aisim"]) ** 2 for p in pts if p["design"] in designs and p["pred"] > 0)
        if best is None or e < best[1]:
            best = (k, e)
    return best[0]


def main():
    trace_stats()
    pts = predictions(1.0)
    g = gate(pts)
    out = dict(trace_stats=TRACE_MEANS, zero_parameter=dict(points=pts, gate=g))
    print("zero-parameter:", json.dumps({k: v for k, v in g.items()}, default=float, indent=1), flush=True)
    for p in pts:
        print(f"  {p['design']:18s} {p['layout']:14s} {p['trace']}: AISim {p['aisim']:.3f} pred {p['pred']:.3f} "
              f"({p['err']:+.1%})")
    if not g["passed"]:
        ks = [round(0.2 + 0.05 * i, 2) for i in range(37)]          # 0.2 .. 2.0
        by_k = {k: predictions(k) for k in ks}
        names = sorted({p["design"] for p in pts})
        k_all = fit_k(by_k, set(names))
        loo = {}
        cv_pts = []
        for held in names:
            kh = fit_k(by_k, set(names) - {held})
            loo[held] = kh
            cv_pts += [p for p in by_k[kh] if p["design"] == held]
        gl = gate(cv_pts)
        out["fitted"] = dict(k_all=k_all, gate_all=gate(by_k[k_all]), loo_k=loo, loo_gate=gl,
                             points_all=by_k[k_all])
        print("fitted k =", k_all, "LOO k:", loo, flush=True)
        print("LOO gate:", json.dumps(gl, default=float, indent=1))
    write(OUT / "validation.json", out)


if __name__ == "__main__":
    main()
