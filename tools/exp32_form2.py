#!/usr/bin/env python3
"""EXP32 amendment, form 2: busiest-group excess sampled from the trace's own in-flight contexts, times the AISim
even-work adjustment β of the evaluator's layout. Same 24 EXP31 points and gate as tools/exp32_validate.py.

e(G, n) = E[max_g S_g - mean_g S_g] / mean context, S_g = sum of n in-flight contexts (request drawn with probability
proportional to its output length; context = input + U(0,1) x output). The step adds t_attn x e(G, n) / n.
Usage: nice python3 -B tools/exp32_form2.py  -> results/EXP32/form2.json (and results/EXP32/excess_table.json)
"""
from __future__ import annotations

import json
import math
import pathlib
import random
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from search import evaluator as E  # noqa: E402
from search import fidelity as F  # noqa: E402
from fidelity_run import seeds, write  # noqa: E402
from exp32_validate import parse, gate, TRACE_MEANS, trace_stats  # noqa: E402

OUT = ROOT / "results" / "EXP32"
TRIALS, SEED = 4000, 20261206
GS = (2, 4, 5, 8, 10, 16, 20, 32)
NS = (1, 2, 3, 4, 6, 8, 10, 12, 14, 16, 20, 24, 28, 32, 40, 48, 56, 64, 80, 96, 128)


def inflight(trace):
    import exp13_replay as rp
    R = [json.loads(x) for x in rp.TRACES[trace].read_text().splitlines()]
    return [(r["input_length"], r["output_length"]) for r in R]


def excess_table(pairs, rng):
    import numpy as np
    gen = np.random.default_rng(rng.randrange(2**32))
    inp = np.array([a for a, _ in pairs], float)
    out = np.array([o for _, o in pairs], float)
    p = out / out.sum()

    def draw(shape):
        i = gen.choice(len(pairs), size=shape, p=p)
        return inp[i] + gen.random(shape) * out[i]
    mu = float(draw(400_000).mean())
    tab = {}
    for g in GS:
        for n in NS:
            sums = draw((TRIALS, g, n)).sum(axis=2)
            tab[f"{g},{n}"] = float((sums.max(axis=1) - sums.mean(axis=1)).mean() / mu)
    return dict(mean_context=mu, e=tab)


def e_of(tab, g, n):
    """Interpolate e(G, n) linearly in n between tabulated points, and in G between tabulated G (log G)."""
    def at_g(gg):
        ns = NS
        n_ = min(max(n, ns[0]), ns[-1])
        j = max(k for k in range(len(ns)) if ns[k] <= n_)
        if j == len(ns) - 1:
            return tab[f"{gg},{ns[j]}"]
        f = (n_ - ns[j]) / (ns[j + 1] - ns[j])
        return tab[f"{gg},{ns[j]}"] * (1 - f) + tab[f"{gg},{ns[j + 1]}"] * f
    if g in GS:
        return at_g(g)
    lo = max(x for x in GS if x <= g)
    hi = min(x for x in GS if x >= g)
    f = (math.log(g) - math.log(lo)) / (math.log(hi) - math.log(lo))
    return at_g(lo) * (1 - f) + at_g(hi) * f


def tok_s(b, I, L, isl, osl, tab):
    import model.chassis as C
    from model.gpu_step import step_time, max_batch
    S = F.SERVING
    _, tau, cf, em = E.SETTING
    P = C.chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
    dev, nchips = b["device"], b["design"].chips
    gw, ep, dp = L["width"], L["ep"], L["dpattn"]
    a = L["attn_tp"] if dp else None
    ctx, target = isl + osl / 2, 1 / S["u"]
    bmax = max_batch(dev, S["model"], S["prec"], gw, dp, isl + osl, pp=1, attn_tp=a)
    G = gw // (a or 1) if dp else 1

    def t(B):
        s = step_time(dev, S["model"], S["prec"], gw, ep, dp, B, ctx, P, attn_tp=a)
        extra = 0.0
        if tab is not None and dp and G >= 2:
            n = max(B / G, 1.0)
            extra = s.t_attn * e_of(tab, G, n) / n
        return s.t_step + extra
    if bmax < 1 or t(1) > target:
        return 0.0
    lo, hi = 1.0, float(bmax)
    if t(hi) <= target:
        lo = hi
    else:
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if t(mid) <= target else (lo, mid)
    return (nchips // gw) * lo / t(lo)


def main():
    trace_stats()
    rng = random.Random(SEED)
    tabs = {tr: excess_table(inflight(tr), rng) for tr in F.SERVING["traces"]}
    write(OUT / "excess_table.json", dict(trials=TRIALS, seed=SEED, tables=tabs))
    for tr, t in tabs.items():
        print(tr, "mean ctx", round(t["mean_context"]), {k: round(t["e"][k], 2) for k in ("8,11" if False else "8,10",
                                                                                            "16,16", "4,48", "2,64")
                                                            if k in t["e"]}, flush=True)
    lay = json.loads((ROOT / "results/EXP31/layouts.json").read_text())
    a31 = json.loads((ROOT / "results/EXP31/analysis.json").read_text())["rows"]
    pts = []
    for name, d in seeds().items():
        v = E.validate(d)
        b, I = E.build_design(v, "mid")
        rows = lay[name]["rows"]
        chosen = parse(rows[0]["layout"])
        for r in rows:
            L = parse(r["layout"])
            for tr, x in r["traces"].items():
                isl, osl, _ = TRACE_MEANS[tr]
                beta = a31[name]["adjustments"][f"balanced|{tr}"]["adjustment"]
                pred = beta * tok_s(b, I, L, isl, osl, tabs[tr]["e"]) / tok_s(b, I, chosen, isl, osl, None)
                pts.append(dict(design=name, layout=r["layout"], trace=tr, aisim=x["factor"], pred=pred, beta=beta,
                                err=pred / x["factor"] - 1, qualified=x["qualified"]))
    g = gate(pts)
    write(OUT / "form2.json", dict(points=pts, gate=g))
    print(json.dumps(g, indent=1, default=float))
    for p in pts:
        print(f"  {p['design']:18s} {p['layout']:14s} {p['trace']}: AISim {p['aisim']:.3f} pred {p['pred']:.3f} "
              f"({p['err']:+.1%})")


if __name__ == "__main__":
    main()
