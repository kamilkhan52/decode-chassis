"""EXP29: re-score the EXP14 archive under evaluator v5 (review corrections C1-C6) and run the preregistered sensitivity
grid on the survivor's die. Inputs: results/EXP29/v42_baseline.json (every distinct checkpoint_600 design scored by the
v4.2 evaluator at 985275e). Output: results/EXP29/analysis.json.

Usage: nice python3 -B tools/exp29_rescore.py
"""
from __future__ import annotations

import copy
import itertools
import json
import math
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from search import device as dv  # noqa: E402
from search import evaluator as ev  # noqa: E402
ev.SWITCH_TRAY_RULE = False  # ran before evaluator v5.5's switch-tray rule (EXP40)
ev.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
ev.SERVING_TERM = False  # EXP29 ran before the v5.4 serving term (EXP34)
from s3_sensitivity import nre_adjusted  # noqa: E402

OUT = ROOT / "results" / "EXP29"
GDDR7_LEADER = 0.5591


def to_v5(d: dict, rate: int) -> dict:
    """Legacy standard-package custom design -> v5 (density dropped, link rate declared); others unchanged."""
    x = copy.deepcopy(d)
    for m in (x, x.get("second_memory") or {}):
        if m.get("memory") == "custom_dram" and m["device"]["package"] == "standard":
            m["device"].pop("d2d_tbps_per_mm", None)
            m["device"]["link_rate_gts"] = rate
    return x


def v5_score(d: dict) -> tuple[float, dict, dict | None]:
    """Best v5 score over the legal link rates (one rate for non-custom designs)."""
    std = d["memory"] == "custom_dram" and d["device"]["package"] == "standard"
    best = (0.0, None, None)
    for rate in (dv.std_rates() if std else (None,)):
        x = to_v5(d, rate) if std else d
        try:
            v = ev.validate(x)
        except ValueError as e:
            s = dict(combined_score=0.0, error=f"invalid: {e}")
            v = None
        else:
            s = ev.score(v)
        if best[1] is None or s["combined_score"] > best[0]:
            best = (s["combined_score"], s, v)
    return best


def short(s: dict) -> dict:
    keep = ("combined_score", "error", "power_kw", "power_kw_provisioned", "die_mm2", "price_usd", "bandwidth_tbs",
            "capacity_tb", "feasible_unfavourable")
    return {k: s[k] for k in keep if k in s}


def c7(v: dict) -> dict:
    """C7 sensitivity: (a) custom die priced from GDDR7's $/GB basis x die/array area x premium; (b) GDDR7 priced on the
    DDR5 area basis 2.9 $/Gb x 8 x (0.431 / 0.25)."""
    import model.chassis as Ch
    I = Ch.load_inputs(3)
    g = I["memory"]["gddr7"]["usd_per_gb"]
    out = {}
    orig_entry = dv.memory_entry
    if v["memory"] == "custom_dram":
        def entry(dev, E):
            x = orig_entry(dev, E)
            arr = dev["die_capacity_gbit"] / dev["bit_density_gbit_mm2"]
            for s in ("low", "mid", "high"):
                x["memory"]["usd_per_gb"][s] = g[s] * max(1.0, 0.25 / dev["bit_density_gbit_mm2"]) \
                    * x["dram_die_mm2"][s] / arr * dv.PREMIUM[s]
            return x
        dv.memory_entry = entry
        try:
            out["custom_priced_from_gddr7_basis"] = short(ev.score(v))
            out["custom_usd_per_gb_mid_gddr7_basis"] = round(entry(v["device"], ev.envelope())["memory"]["usd_per_gb"]["mid"], 2)
        finally:
            dv.memory_entry = orig_entry
        out["custom_usd_per_gb_mid_base"] = orig_entry(v["device"], ev.envelope())["memory"]["usd_per_gb"]["mid"]
    else:
        import model.chassis as Chm
        orig_load = Chm.load_inputs

        def load(ver=3):
            J = copy.deepcopy(orig_load(ver))
            if ver == 3:
                J["memory"]["gddr7"]["usd_per_gb"].update(low=1.5 * 8 * 0.431 / 0.25, mid=2.9 * 8 * 0.431 / 0.25,
                                                          high=3.6 * 8 * 0.431 / 0.25)
            return J
        Chm.load_inputs = load
        try:
            out["gddr7_priced_on_ddr5_area_basis"] = short(ev.score(v))
        finally:
            Chm.load_inputs = orig_load
    return out


def grid_point(p):
    bw, rate, u, c, fpb, lanes = p
    surv = json.loads((ROOT / "results/EXP14/s3_best_survivor.json").read_text())["design"]
    dev = dict(package="standard", die_capacity_gbit=18.0, bit_density_gbit_mm2=0.25, bandwidth_per_die_gbs=bw,
               link_rate_gts=rate)
    row = dict(bw=bw, rate=rate, units=u, chips=c, fpb=fpb, lanes=lanes)
    try:
        v = ev.validate({**surv, "device": dev, "units_per_chip": u, "chips": c, "flop_per_byte": fpb,
                         "serdes_lanes": lanes})
    except ValueError as e:
        return dict(row, score=0.0, error=str(e)[:120])
    s = ev.score(v)
    return dict(row, score=s["combined_score"], error=(s.get("error") or "")[:120])


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    base = json.loads((OUT / "v42_baseline.json").read_text())
    rows = []
    for r in base:
        d = r["design"]
        sc, s, v = v5_score(d)
        fam = d["memory"] + (":" + d["device"]["package"] if d["memory"] == "custom_dram" else "") + \
            ("+" + d["second_memory"]["memory"] if d.get("second_memory") else "")
        rows.append(dict(family=fam, programs=len(r["programs"]), v42=r["v42"], v5=sc, v5_error=s.get("error"),
                         v5_link_rate_gts=(v or {}).get("device", {}).get("link_rate_gts"), design_v42=d,
                         units_per_chip=d["units_per_chip"], chips=d["chips"]))
    commodity = [x for x in rows if not x["family"].startswith("custom_dram")]
    regression = dict(n=len(commodity), identical=sum(abs(x["v42"] - x["v5"]) < 5e-5 for x in commodity),
                      mismatches=[x for x in commodity if abs(x["v42"] - x["v5"]) >= 5e-5])
    custom = [x for x in rows if x["family"].startswith("custom_dram")]
    custom_rise = [x for x in custom if x["v5"] > x["v42"] + 5e-5]
    print(f"regression: {regression['identical']}/{regression['n']} commodity designs identical; "
          f"{len(custom_rise)} custom designs rose", flush=True)

    # Preregistered grid on the survivor's die (18 Gb, 0.25 Gb/mm2, 120 GB/s); bandwidth 90 GB/s is post-hoc.
    surv = json.loads((ROOT / "results/EXP14/s3_best_survivor.json").read_text())["design"]
    pts = list(itertools.product((120.0, 90.0), (16, 24), range(24, 50, 2), (12, 13, 14, 16, 18, 20, 24),
                                 (250, 300, 350, 400, 450), (16, 24)))
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as pool:
        grid = list(pool.map(grid_point, pts, chunksize=20))
    print(f"grid {len(grid)} points, {time.time() - t0:.0f} s", flush=True)
    feas = sorted((g for g in grid if g["score"] > 0), key=lambda g: -g["score"])
    best_by = {}
    for g in feas:
        best_by.setdefault((g["bw"], g["rate"]), g)
    why = {}
    for g in grid:
        if g["score"] == 0:
            k = g["error"].split(":")[1].strip()[:40] if ":" in g["error"] else g["error"][:40]
            why[k] = why.get(k, 0) + 1

    def detail(g):
        dev = dict(package="standard", die_capacity_gbit=18.0, bit_density_gbit_mm2=0.25,
                   bandwidth_per_die_gbs=g["bw"], link_rate_gts=g["rate"])
        v = ev.validate({**surv, "device": dev, "units_per_chip": g["units"], "chips": g["chips"],
                         "flop_per_byte": g["fpb"], "serdes_lanes": g["lanes"]})
        s = ev.score(v)
        b, _ = ev.build_design(v)
        h = ev.heldout(v)
        x = dv.memory_entry(v["device"], ev.envelope())
        dv.STRETCH_32GTS = True
        try:
            st = v5_score(to_v5({**v, "device": {k: w for k, w in v["device"].items() if k != "d2d_tbps_per_mm"}}, 32))
            stretch = dict(score=st[0], error=st[1].get("error"))
        finally:
            dv.STRETCH_32GTS = False
        return dict(design=v, score=short(s), ratios={k: w for k, w in s.items() if k.startswith("ratio_")},
                    heldout_workloads=h["heldout_workloads"]["combined_score"],
                    prices_high=h["prices_high"]["combined_score"], prices_low=h["prices_low"]["combined_score"],
                    nre=nre_adjusted(v, s), floorplan=b["floorplan"], package_mm2=round(b["package_mm2"]),
                    substrate_premium_usd=round(b["substrate_premium_usd"]), link=x["link"],
                    link_pj_per_payload_bit=x["link_pj_scen"], dram_die_mm2=x["dram_die_mm2"]["mid"],
                    usd_per_gb_mid=x["memory"]["usd_per_gb"]["mid"], stretch_32gts_same_design=stretch, c7=c7(v))

    best = detail(feas[0]) if feas else None
    gddr7 = json.loads((ROOT / "results/EXP14/s3_best_gddr7.json").read_text())["design"]
    g7 = ev.validate(gddr7)
    gs = ev.score(g7)
    g7d = dict(design=g7, score=short(gs), nre=nre_adjusted(g7, gs), c7=c7(g7))
    # The survivor and its sister, translated (best legal rate), and the review's named fallbacks.
    named = {}
    for name, (u, c) in dict(survivor_48x13=(48, 13), review_46x13=(46, 13), review_42x14=(42, 14),
                             review_fallback_38x16=(38, 16)).items():
        sc, s, v = v5_score({**surv, "units_per_chip": u, "chips": c})
        named[name] = dict(score=sc, error=s.get("error"), link_rate_gts=(v or {}).get("device", {}).get("link_rate_gts"))
    # Stretch: the 32 GT/s link allowed (never in the search): best over the grid's units/chips at 120 GB/s.
    dv.STRETCH_32GTS = True
    try:
        st = []
        for u, c, fpb in itertools.product(range(24, 50, 2), (12, 13, 14, 16, 18, 20), (300, 365, 400)):
            v = ev.validate({**surv, "device": dict(package="standard", die_capacity_gbit=18.0, bit_density_gbit_mm2=0.25,
                                                    bandwidth_per_die_gbs=120.0, link_rate_gts=32),
                             "units_per_chip": u, "chips": c, "flop_per_byte": fpb})
            s = ev.score(v)
            st.append(dict(units=u, chips=c, fpb=fpb, score=s["combined_score"]))
        stretch_best = max(st, key=lambda g: g["score"])
    finally:
        dv.STRETCH_32GTS = False

    out = dict(evaluator="v5 (EXP29)", baseline="v4.2 at 985275e", regression=regression,
               custom_rose=[dict(v42=x["v42"], v5=x["v5"], design=x["design_v42"]) for x in custom_rise],
               archive_rows=sorted(rows, key=lambda x: -x["v42"]), named_designs=named,
               grid=dict(n=len(grid), feasible=len(feas), best_by_bw_rate={f"{k[0]:g}GBps_{k[1]}GTs": v
                                                                             for k, v in best_by.items()},
                         top10=feas[:10], infeasible_reasons=why),
               best_custom_v5=best, gddr7_leader=g7d, stretch_32gts_best=stretch_best,
               ruling=None, cpu_seconds=round(time.time() - t0, 1))
    if best:
        b = best["score"]["combined_score"]
        out["ruling"] = ("custom family stays the lead (>= 1.10 x GDDR7)" if b >= 0.615 else
                         "kept as a seed, not separated from GDDR7" if b >= GDDR7_LEADER else
                         "GDDR7 leads; custom family eliminated under public evidence")
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(dict(regression={k: v for k, v in regression.items() if k != "mismatches"},
                          named=named, best=best and best["score"], best_design=best and best["design"],
                          best_nre=best and best["nre"], gddr7=gs["combined_score"], stretch=stretch_best,
                          ruling=out["ruling"], seconds=out["cpu_seconds"]), indent=1, default=str))


if __name__ == "__main__":
    main()
