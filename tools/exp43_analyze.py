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


def main():
    a41 = json.loads((ROOT / "results" / "EXP41" / "analysis.json").read_text())
    nvl = a41["b300_over_nvl72_per_4yr_usd"]["mid_typical"]
    out = {"routes": {}, "curves": {}, "grid": {}}
    for route in ROUTES:
        p = OUT / f"grid_{route}.jsonl"
        rows = [json.loads(l) for l in p.read_text().splitlines()]
        ok = [r for r in rows if r["combined_score"] > 0]
        out["grid"][route] = dict(designs=len(rows), legal=len(ok))
        curve = {}
        for r in ok:
            u = r["design"]["units_per_chip"]
            if u not in curve or r["combined_score"] > curve[u]["combined_score"]:
                curve[u] = r
        out["curves"][route] = [dict(units=u, bw_per_chip_tbs=round(bw_per_chip(r["design"]), 3),
                                     gb_per_chip=u * r["design"]["capacity_gb_per_unit"], score=r["combined_score"],
                                     price_usd=r["price_usd"], design=r["design"]) for u, r in sorted(curve.items())]
        best = max(ok, key=lambda r: r["combined_score"])
        d = best["design"]
        out["routes"][route] = detail(d, nvl)
        out["routes"][route]["sensitivities"] = sensitivities(d)
        one = [r for r in ok if r["design"].get("logic_dies", 1) == 1]
        if route != "gddr7" and one:
            out["routes"][route]["best_one_logic_die"] = brief(max(one, key=lambda r: r["combined_score"])) | \
                {"design": max(one, key=lambda r: r["combined_score"])["design"]}
        print(route, json.dumps({k: out["routes"][route][k] for k in ("combined_score", "design", "price_usd", "vs_nvl72",
                                                                        "heldout", "tok_per_tbs")}), flush=True)
        print("  sens", json.dumps(out["routes"][route]["sensitivities"]), flush=True)
    for name, c in a41["chassis"].items():      # the two G5 leaders on the same axis
        d = c["design"]
        r = sc(d)
        bwc = 4.8 if d["memory"] == "custom_dram" else bw_per_chip(d)
        out["routes"][f"leader_{name}"] = brief(r) | dict(design=d, bw_per_chip_tbs=bwc, vs_nvl72=c["vs_nvl72_per_4yr_usd"]["mid_typical"]["search_gm"])
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
