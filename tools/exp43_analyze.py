"""EXP43 steps 2-4: best design per memory route and per memory-per-chip step, held-out and price checks,
route-specific sensitivities, GB300 NVL72 comparison, tokens per TB/s. Reads results/EXP43/grid_*.jsonl.
Output: results/EXP43/analysis.json
"""
from __future__ import annotations

import copy
import json
import math
import sys
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP43"
ROUTES = ("hbm3e", "hbm4", "gddr7_fanout", "gddr7")
F_GPU = 1.546            # EXP42: B300 measured / model on DeepSeek-R1 (the uplift the chassis is not credited with)

from search import evaluator as E  # noqa: E402
E.ENERGY_ON_PROVISIONED = False  # EXP43 ran on v5.6: chassis energy at its mid-input draw (v5.7 moved it to provisioned power)
E.JOINT_PERIMETER = False  # EXP43 ran on v5.6 (v5.7 adds the joint HBM + SerDes perimeter rule)
import model.chassis as Ch  # noqa: E402


def bw_per_chip(d):
    return d["units_per_chip"] * E.MEM[d["memory"]]["bits"] * d["pin_rate_gbps"] / 8 / 1e3


@contextmanager
def patched(inputs=None, **attrs):
    """Temporarily patch evaluator attributes and/or the v3 inputs (a function that edits the loaded dict)."""
    old = {k: getattr(E, k) for k in attrs}
    load = Ch.load_inputs
    for k, v in attrs.items():
        setattr(E, k, v)
    if inputs:
        def patched_load(version=2):
            I = load(version)
            inputs(I)
            return I
        Ch.load_inputs = patched_load
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(E, k, v)
        Ch.load_inputs = load


def brief(r):
    return {k: r.get(k) for k in ("combined_score", "error", "price_usd", "power_kw", "power_kw_provisioned", "die_mm2",
                                  "bandwidth_tbs", "capacity_tb", "feasible_unfavourable")} | \
        {k: v for k, v in r.items() if k.startswith("ratio_")}


def sc(d, **kw):
    try:
        return E.score(E.validate(copy.deepcopy(d)), **kw)
    except Exception as e:  # noqa: BLE001
        return dict(combined_score=0.0, error=f"{type(e).__name__}: {e}"[:200])


def detail(d, nvl):
    r = sc(d, include_layouts=True)
    b, I = E.build_design(E.validate(copy.deepcopy(d)))
    out = brief(r)
    out["design"] = d
    out["bw_per_chip_tbs"], out["gb_per_chip"] = round(bw_per_chip(d), 3), d["units_per_chip"] * d["capacity_gb_per_unit"]
    out["parts_usd"] = {k: round(v) for k, v in b["parts"].items()}
    out["chip_usd"], out["chip_w"] = round(b["chip_usd"]), round(b["chip_w"])
    out["package_mm2"], out["package_yield"] = b.get("package_mm2"), b.get("package_yield")
    out["layouts"] = {k: ({x: v[x] for x in ("tok_s", "batch", "draft", "width", "ep", "dpattn", "attn_tp", "groups")}
                          | {"ms": {a: round(c, 2) for a, c in v["ms"].items()}}) if v else None
                      for k, v in r.get("layouts", {}).items()}
    out["tok_per_tbs"] = {k: round(v["tok_s"] / r["bandwidth_tbs"], 1) for k, v in r.get("layouts", {}).items() if v}
    per = {k[6:]: v for k, v in r.items() if k.startswith("ratio_")}
    vs = [per[k] * nvl[k] for k in per]
    out["vs_nvl72"] = round(math.exp(sum(math.log(x) for x in vs) / len(vs)), 4) if all(x > 0 for x in vs) else 0.0
    h = E.heldout(copy.deepcopy(d))
    out["heldout"] = {k: v.get("combined_score") for k, v in h.items()}
    return out


def sensitivities(d):
    mem = d["memory"]
    s = {}
    base = sc(d)["combined_score"]
    with patched(SERVING_TERM=False):
        s["serving_charge_off"] = sc(d)["combined_score"]
    with patched(SETTING=("mid", 53, 1.0, 0.762)):
        s["memory_efficiency_as_b300_0.762"] = sc(d)["combined_score"]
    with patched(SERVING_TERM=False, SETTING=("mid", 53, 1.0, 0.762)):
        s["evaluated_as_b300_model"] = sc(d)["combined_score"]            # no group charge, B300's memory efficiency
        s["evaluated_as_b300_measured"] = round(s["evaluated_as_b300_model"] * F_GPU, 4)   # plus the GPU's measured uplift
    s["credited_gpu_uplift_only"] = round(base * F_GPU, 4)

    def energy(I):   # compute energy at what B300 demonstrates (EXP26: 0.161 W per TFLOP/s residual), provisioning too
        I["silicon"]["fp8_w_per_tflops"] = {"low": 0.161, "mid": 0.161, "high": 0.23}
    with patched(inputs=energy):
        s["compute_energy_b300_demonstrated"] = sc(d)["combined_score"]
    if mem in ("hbm3e", "hbm4"):
        with patched(MEMORY_MARGIN=False):
            s["memory_at_cost"] = sc(d)["combined_score"]
        typ = {"hbm3e": 9.2, "hbm4": 11.0}[mem]
        with patched(RATE_CAP={**E.RATE_CAP, (mem, None): 99.0}):      # reporting only: the scored rate is pinned at 8.0
            s[f"pin_rate_typical_{typ}"] = brief(sc({**d, "pin_rate_gbps": typ}))
        for m in (0.0, 0.65, 0.75):
            def margin(I, m=m):
                I["silicon"]["silicon_margin"]["mid"] = m
            with patched(inputs=margin):
                s[f"seller_margin_{m}"] = sc(d)["combined_score"]
    if mem == "gddr7_fanout":
        for key, lab in (("shoreline_mm", "chiplet_edge_as_navi31_3.05mm"), ("io_pj_per_bit", "energy_unfavourable")):
            def f(I, key=key):
                M = I["memory"]["gddr7_fanout"]
                M[key]["mid"] = M[key]["high"]
            with patched(inputs=f):
                s[lab] = brief(sc(d))

        def pk(I):
            p = I["memory"]["gddr7_fanout"]["package"]
            p["attach_yield"]["mid"], p["usd_per_mm2"]["mid"], p["unit_usd"]["mid"] = 0.972, 0.65, 5
        with patched(inputs=pk):
            s["package_cost_and_yield_unfavourable"] = sc(d)["combined_score"]

        def margin_mem(I):
            p = I["memory"]["gddr7_fanout"]["package"]
            p["memory_margin"] = True
        with patched(inputs=margin_mem):
            s["memory_sold_with_margin"] = sc(d)["combined_score"]
    return s


def refine(d, need_unfavourable=False):
    """Local refinement around a grid best: off-grid chips, FLOP per byte and lanes (up to the language's 64), both
    fabrics (plain sweep). need_unfavourable keeps only designs that still build at unfavourable technology inputs."""
    def val(c):
        r = sc(c)
        if need_unfavourable and not r.get("feasible_unfavourable"):
            return 0.0
        return r["combined_score"]
    best, bs = d, val(d)
    n, f, l = d["chips"], d["flop_per_byte"], d["serdes_lanes"]
    for chips in range(max(2, n - 2), n + 3):
        for fpb in (f - 50, f - 25, f, f + 25, f + 50):
            for lanes in sorted({l, max(4, l - 4), l + 4, l + 8, l + 16, 48, 64}):
                if lanes > 64:
                    continue
                for fab in ("switch", "torus2d"):
                    c = {k: v for k, v in d.items() if k != "fabric"} | dict(chips=chips, flop_per_byte=float(fpb), serdes_lanes=lanes)
                    if fab != "switch":
                        c["fabric"] = fab
                    v = val(c)
                    if v > bs + 1e-9:
                        best, bs = c, v
    return best, bs


def best_under(rows, k=40, **patch):
    """Re-score the top k grid designs of each units-per-chip step under a patch; the best legal one."""
    by = {}
    for r in rows:
        by.setdefault(r["design"]["units_per_chip"], []).append(r)
    top = None
    with patched(**patch):
        for u, rs in by.items():
            for r in sorted(rs, key=lambda r: -r["combined_score"])[:k]:
                v = sc(r["design"])
                if v["combined_score"] > 0 and (top is None or v["combined_score"] > top["combined_score"]):
                    top = brief(v) | {"design": r["design"]}
    return top


def rows_legal_or_edge(rows):
    """Shortlist for a harsher die-edge rule: legal designs only (a harsher edge never makes an illegal design legal)."""
    return [r for r in rows if r["combined_score"] > 0]


def main():
    a41 = json.loads((ROOT / "results" / "EXP41" / "analysis.json").read_text())
    nvl = a41["b300_over_nvl72_per_4yr_usd"]["mid_typical"]
    out = {"routes": {}, "curves": {}, "grid": {}}
    routes = tuple(sys.argv[1:]) or ROUTES            # a subset is a dry run: written to analysis_partial.json
    for route in routes:
        p = OUT / f"grid_{route}.jsonl"
        rows = [json.loads(l) for l in p.read_text().splitlines()]
        ok = [r for r in rows if r["combined_score"] > 0]
        out["grid"][route] = dict(designs=len(rows), legal=len(ok))
        curve = {}
        for r in ok:
            u = r["design"]["units_per_chip"]
            if u not in curve or r["combined_score"] > curve[u]["combined_score"]:
                curve[u] = r
        out["curves"][route] = []
        for u, r in sorted(curve.items()):          # each step's grid best, then refined locally
            dd, v = refine(r["design"])
            rr = sc(dd)
            out["curves"][route].append(dict(units=u, bw_per_chip_tbs=round(bw_per_chip(dd), 3),
                                             gb_per_chip=u * dd["capacity_gb_per_unit"], score=v, grid_score=r["combined_score"],
                                             price_usd=rr["price_usd"], feasible_unfavourable=rr["feasible_unfavourable"], design=dd))
            print("  curve", route, u, r["combined_score"], "->", v, flush=True)
        top = max(out["curves"][route], key=lambda c: c["score"])
        d = top["design"]
        best = max(ok, key=lambda r: r["combined_score"])
        out["grid"][route].update(grid_best=best["combined_score"], grid_best_design=best["design"], refined_best=top["score"])
        rob = [r for r in ok if r.get("feasible_unfavourable")]
        if rob:
            rb = max(rob, key=lambda r: r["combined_score"])
            rd, rv = refine(rb["design"], need_unfavourable=True)
            out["routes_robust"] = out.get("routes_robust", {})
            out["routes_robust"][route] = brief(sc(rd)) | dict(design=rd, bw_per_chip_tbs=round(bw_per_chip(rd), 3))
            print("  robust", route, rv, rd, flush=True)
        out["routes"][route] = detail(d, nvl)
        out["routes"][route]["sensitivities"] = sensitivities(d)
        if route == "gddr7_fanout":
            def navi(I):
                M = I["memory"]["gddr7_fanout"]
                M["shoreline_mm"]["mid"] = M["shoreline_mm"]["high"]

            def gentle(I):       # the custom-DRAM route's attach yield (search/device.py ATTACH_YIELD mid)
                I["memory"]["gddr7_fanout"]["package"]["attach_yield"]["mid"] = 0.998
            # every grid design is a candidate: feasibility changes under the patch, so rank by the grid score only as a
            # shortlist (top 40 per step, including steps that were infeasible designs' neighbours)
            out["routes"][route]["best_with_chiplet_edge_as_navi31"] = best_under(rows_legal_or_edge(rows), inputs=navi)
            out["routes"][route]["best_with_attach_yield_0.998"] = best_under(ok, inputs=gentle)
            out["routes"][route]["best_at_most_32_devices"] = (lambda r: brief(r) | {"design": r["design"]})(
                max((r for r in ok if r["design"]["units_per_chip"] <= 32), key=lambda r: r["combined_score"]))
        one = [r for r in ok if r["design"].get("logic_dies", 1) == 1]
        if route != "gddr7" and one:
            out["routes"][route]["best_one_logic_die"] = brief(max(one, key=lambda r: r["combined_score"])) | \
                {"design": max(one, key=lambda r: r["combined_score"])["design"]}
        print(route, json.dumps({k: out["routes"][route][k] for k in ("combined_score", "design", "price_usd", "vs_nvl72",
                                                                        "heldout", "tok_per_tbs")}), flush=True)
        print("  sens", json.dumps(out["routes"][route]["sensitivities"]), flush=True)
    # Memory price per TB/s of bandwidth at mid 2026 prices, smallest capacity per unit [model inputs]
    I = Ch.load_inputs(3)["memory"]
    mp = {}
    for mem, rate, cap in (("gddr7", 30.0, 3), ("gddr7_fanout", 28.0, 3), ("hbm3e", 8.0, 24), ("hbm4", 8.0, 24)):
        tbs = E.MEM[mem]["bits"] * rate / 8 / 1e3
        at_cost = cap * I[mem]["usd_per_gb"]["mid"] / tbs
        pk = I[mem].get("package")
        row = dict(gb_per_unit=cap, tbs_per_unit=tbs, memory_at_cost_usd_per_tbs=round(at_cost))
        if pk:
            row["attach_parts_usd_per_tbs"] = round(pk["unit_usd"]["mid"] / tbs)
            if pk["memory_margin"]:      # eight stacks plus one die: yield 0.9815^9, then the seller's margin 0.5
                row["as_sold_in_module_usd_per_tbs"] = round(at_cost / pk["attach_yield"]["mid"] ** 9 / 0.5)
        mp[mem] = row
    out["memory_usd_per_tbs"] = mp
    for name, c in a41["chassis"].items():      # the two G5 leaders on the same axis
        d = c["design"]
        r = sc(d)
        bwc = 4.8 if d["memory"] == "custom_dram" else bw_per_chip(d)
        out["routes"][f"leader_{name}"] = brief(r) | dict(design=d, bw_per_chip_tbs=bwc, vs_nvl72=c["vs_nvl72_per_4yr_usd"]["mid_typical"]["search_gm"])
        out["routes"][f"leader_{name}"]["sensitivities"] = sensitivities(d)
    (OUT / ("analysis.json" if routes == ROUTES else "analysis_partial.json")).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
