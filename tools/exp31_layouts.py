#!/usr/bin/env python3
"""EXP31 post-hoc sensitivity (registered in the EXP31 note after the 2x2 design's 0.50 factor): may the chassis pick
another parallel layout once the busiest attention group is charged?

The evaluator picks the layout that is fastest at the *mean* context. With the busiest group charged, a layout with
fewer, larger attention groups (wider attention tensor parallelism) or none at all (pure tensor-parallel attention, which
has no group skew) may serve real traffic better. For each seed design this enumerates every single-stage layout of
model/chassis.py `evaluate` (same loop, drafts off), keeps those within 60% of the best steady state, replays each on
the two Mooncake traces with the slowest group charged (grouped table) or pooled (no data-parallel attention), and
reports factor_L = geomean over traces of (trace goodput_L / synthetic goodput of the evaluator's layout) / B300 factor,
which multiplies the evaluator score like the preregistered factor. Cached per design hash and layout.

Usage: nice python3 -B tools/exp31_layouts.py [seed ...]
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

OUT = ROOT / "results" / "EXP31" / "layouts.json"
KEEP = 0.6


def all_layouts(b, I):
    """Single-stage layouts of model/chassis.py evaluate (pp = 1, no drafts), each at the per-user speed target."""
    import model.chassis as C
    from model.gpu_step import step_time, max_batch
    S = F.SERVING
    _, tau, cf, em = E.SETTING
    P = C.chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
    dev, n = b["device"], b["design"].chips
    ctx, ctx_max, target = S["isl"] + S["osl"] / 2, S["isl"] + S["osl"], 1 / S["u"]
    out = []
    for gw in C.layout_widths(dev, n):
        opts = [(1, False, None)] + ([(gw, False, None)] + [(gw, True, a) for a in C.layout_widths(dev, gw) if a < gw]
                                     if gw > 1 else [])
        for ep, dp, a in opts:
            if not C.layout_ok(dev, gw, dp, a):
                continue
            bmax = max_batch(dev, S["model"], S["prec"], gw, dp, ctx_max, pp=1, attn_tp=a)
            if bmax < 1:
                continue
            t = lambda B: step_time(dev, S["model"], S["prec"], gw, ep, dp, B, ctx, P, attn_tp=a).t_step
            if t(1) > target:
                continue
            lo, hi = 1.0, float(bmax)
            if t(hi) <= target:
                lo = hi
            else:
                for _ in range(30):
                    mid = (lo + hi) / 2
                    lo, hi = (mid, hi) if t(mid) <= target else (lo, mid)
            out.append(dict(tok_s=(n // gw) * lo / t(lo), width=gw, ep=ep, dpattn=dp, attn_tp=a or (1 if dp else gw),
                            pp=1, groups=n // gw, batch=lo, tpot_ms=t(lo) * 1e3, kv_limited=lo >= bmax - 1e-6,
                            draft=0, accept=1.0))
    return out


def layout_tag(L):
    return f"w{L['width']}_ep{L['ep']}_{'dp' if L['dpattn'] else 'tp'}{L['attn_tp']}"


def run_design(name, d):
    import model.chassis as C
    from chassis_timing_table import make_table
    v = E.validate(d)
    base = json.loads(F.cache_path(v, "serving_slowest").read_text())
    synth = {tr: base["cells"][f"slowest|{tr}|synthetic"]["output_tok_s"] for tr in F.SERVING["traces"]}
    b, I = E.build_design(v, "mid")
    lays = all_layouts(b, I)
    best = max(L["tok_s"] for L in lays)
    rows = []
    real = C.evaluate
    for L in sorted(lays, key=lambda L: -L["tok_s"]):
        if L["tok_s"] < KEEP * best:
            continue
        wd = F.CACHE / base["hash"] / "layouts" / layout_tag(L)
        wd.mkdir(parents=True, exist_ok=True)
        C.evaluate = lambda *a, **k: dict(L)              # make_table reads the layout from evaluate()
        try:
            S = F.SERVING
            t = make_table(v, S["model"], S["prec"], S["isl"], S["osl"], S["u"])
        finally:
            C.evaluate = real
        grouped = t["dpattn"] and t["replica_width_chips"] // t["attn_tp"] >= 2
        if grouped:
            t = F.grouped_tables(t)["tables"]["slowest"]
        p = wd / "t_layout.json"
        p.write_text(json.dumps(t))
        p.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
        rp = F._replay_module(wd)
        c0 = max(8, int(L["batch"] * L["groups"]))
        per = {}
        for tr in S["traces"]:
            r = rp.goodput(str(p), tr, False, c0, include_runs=True)
            share = (r.get("selected") or {}).get("window_share")
            fallback = False
            if r.get("window_capped") and (share or 0) < F.WINDOW_MIN:
                # Latency never bound before the trace ran out (capacity-bound layout: throughput flat, TPOT flat).
                # Use the best run that meets TPOT and has a qualifying window (EXP43 HBM4, 2026-12-11; this path
                # crashed before, so earlier results are unchanged).
                good = [x for x in r["runs"].values() if x["median_tpot_ms"] <= rp.TPOT_MS
                        and (x.get("window_share") or 0) >= F.WINDOW_MIN]
                if good:
                    b = max(good, key=lambda x: x["output_tok_s"])
                    r = dict(r, output_tok_s=b["output_tok_s"], concurrency=b["concurrency"], selected=b)
                    share, fallback = b["window_share"], True
            g = F.gpu_reference(tr)
            per[tr] = dict(trace_tok_s=r["output_tok_s"], concurrency=r["concurrency"], window_share=share,
                           qualified=(share or 0) >= F.WINDOW_MIN, capacity_bound_fallback=fallback,
                           factor=r["output_tok_s"] / synth[tr] / g["factor"])
        q = [x["factor"] for x in per.values() if x["qualified"] and x["factor"] > 0]
        rows.append(dict(layout=layout_tag(L), steady_tok_s=L["tok_s"], steady_rel=L["tok_s"] / best,
                         grouped=grouped, seqs_per_group=L["batch"] / max(1, (L["width"] // L["attn_tp"]
                                                                               if L["dpattn"] else 1)),
                         traces=per, factor=math.exp(sum(map(math.log, q)) / len(q)) if q else None))
        print(name, json.dumps({k: rows[-1][k] for k in ("layout", "steady_rel", "factor")}), flush=True)
    ok = [r for r in rows if r["factor"]]
    pick = max(ok, key=lambda r: r["factor"]) if ok else None
    score = E.score(v)["combined_score"]
    return dict(hash=base["hash"], score=score, prereg_factor=base["factor"], rows=rows,
                best_layout=pick and pick["layout"], best_factor=pick and pick["factor"],
                corrected_best_layout=pick and round(score * pick["factor"], 4))


def main(names):
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    for name, d in seeds().items():
        if names and name not in names:
            continue
        out[name] = run_design(name, d)
        write(OUT, out)
    if all(k in out for k in ("custom_2x2_48x16", "gddr7_leader")):
        out["ratio_2x2_over_gddr7_best_layout"] = round(out["custom_2x2_48x16"]["corrected_best_layout"] /
                                                        out["gddr7_leader"]["corrected_best_layout"], 4)
    write(OUT, out)
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: v[kk] for kk in ("best_layout", "best_factor",
                                                                                 "corrected_best_layout")})
                      for k, v in out.items()}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
