#!/usr/bin/env python3
"""EXP34: the EXP32 form-2 busiest-group term out of sample (EXP33 hook designs) and form 3 (form 2 + a floor of 20
sequences per data-parallel attention group). Form-2 code is imported unchanged; `tok_s_b` re-implements its batch
search only to expose the batch, and is asserted equal to form 2's `tok_s` on every point.
Usage: nice python3 -B tools/exp34_oos.py  -> results/EXP34/analysis.json"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import exp32_form2 as F2  # noqa: E402  (imports fidelity_run, which pins ruleset v5.1 for EXP31's designs)
from exp32_validate import parse, gate, TRACE_MEANS, trace_stats  # noqa: E402
from fidelity_run import seeds, write  # noqa: E402
from search import device as dv  # noqa: E402
from search import evaluator as E  # noqa: E402
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results" / "EXP34" / "analysis.json"
FLOOR = 20.0


def tok_s_b(b, I, L, isl, osl, tab):
    """Form 2's tok_s, also returning the batch per replica and the number of attention groups."""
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
            extra = s.t_attn * F2.e_of(tab, G, n) / n
        return s.t_step + extra
    if bmax < 1 or t(1) > target:
        return 0.0, 0.0, G
    lo, hi = 1.0, float(bmax)
    if t(hi) <= target:
        lo = hi
    else:
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if t(mid) <= target else (lo, mid)
    return (nchips // gw) * lo / t(lo), lo, G


def points(designs, hook, tabs, tag):
    pts = []
    for name, d in designs.items():
        v = E.validate(d)
        b, I = E.build_design(v, "mid")
        rows = hook[name]["rows"]
        chosen = parse(rows[0]["layout"])
        for r in rows:
            L = parse(r["layout"])
            for tr, x in r["traces"].items():
                isl, osl, _ = TRACE_MEANS[tr]
                beta = hook[name]["adjustments"][f"balanced|{tr}"]["adjustment"]
                num, B, G = tok_s_b(b, I, L, isl, osl, tabs[tr]["e"])
                assert abs(num - F2.tok_s(b, I, L, isl, osl, tabs[tr]["e"])) < 1e-9
                den = F2.tok_s(b, I, chosen, isl, osl, None)
                pred = beta * num / den
                n = B / G if L["dpattn"] and G >= 2 else None
                pts.append(dict(set=tag, design=name, layout=r["layout"], trace=tr, aisim=x["factor"], pred=pred,
                                beta=beta, err=pred / x["factor"] - 1, qualified=x["qualified"], groups=G,
                                seqs_per_group=n, allowed=(n is None or n >= FLOOR)))
    return pts


def main():
    trace_stats()
    tabs = json.loads((ROOT / "results/EXP32/excess_table.json").read_text())["tables"]
    a31 = json.loads((ROOT / "results/EXP31/analysis.json").read_text())["rows"]
    lay31 = json.loads((ROOT / "results/EXP31/layouts.json").read_text())
    hook31 = {k: dict(rows=lay31[k]["rows"], adjustments=a31[k]["adjustments"]) for k in seeds()}
    ins = points(seeds(), hook31, tabs, "in_sample_EXP31")

    dv.RULESET = "v5.3"
    dv._floorplan_cached.cache_clear()
    from exp30_split_grid import design
    hook33 = json.loads((ROOT / "results/EXP33/hook.json").read_text())
    new = {"custom_1x2_40x16": design(("1x2", 16, 40, 16, 300.0)),
           "custom_1die_32x20": design(("1x1", 16, 32, 20, 300.0))}
    oos = points(new, hook33, tabs, "out_of_sample_EXP33")

    form2_oos = gate(oos)
    allowed = [p for p in ins + oos if p["allowed"]]
    form3 = gate(allowed)
    form3_custom_best_ok = all(abs(v["err"]) <= 0.10 for k, v in form3["best"].items() if k.startswith("custom"))
    form3_pass = form3["all_points_ok"] and form3_custom_best_ok
    res = dict(floor=FLOOR, points=ins + oos, form2_out_of_sample=form2_oos,
               form3_in_sample=gate([p for p in ins if p["allowed"]]),
               form3_out_of_sample=gate([p for p in oos if p["allowed"]]), form3_all=form3,
               form3_custom_best_ok=form3_custom_best_ok, form3_passes=form3_pass,
               ruling=("form 3 passes: G5 objective = steady x form-3 factor (beta = 1), floor 20, hook top 5"
                       if form3_pass else
                       "form 3 fails: G5 keeps layouts with >= 40 sequences per group or TP attention; hook top 10"))
    write(OUT, res)
    for p in ins + oos:
        n = "  -  " if p["seqs_per_group"] is None else f"{p['seqs_per_group']:5.1f}"
        print(f"{p['set'][:3]} {p['design']:18s} {p['layout']:14s} {p['trace']:4s} n={n} "
              f"AISim {p['aisim']:.3f} pred {p['pred']:.3f} ({p['err']:+.1%}){'' if p['allowed'] else '  [below floor]'}")
    print(json.dumps({k: res[k] for k in ("form2_out_of_sample", "form3_all", "form3_passes", "ruling")},
                     indent=1, default=float))


if __name__ == "__main__":
    main()
