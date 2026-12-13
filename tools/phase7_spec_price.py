"""Phase 7 on the speculation basis: memory-price and seller's-margin break-even of the three replayed designs (EXP44 seeds,
evaluator v5.7) with speculative decoding on both sides. Arithmetic on existing results, no replays:

  ratio(x) = ratio_spec(1) * C4(1) / C4(x)

where ratio_spec(1) is each workload's standing ratio with drafts on both sides (Qwen3: EXP57 applied / EXP60 range;
Llama-70B: EXP63 cells; DeepSeek-R1: EXP44 hook corrected_r1, MTP on both sides since EXP02) and C4 is the chassis's four-year
cost (purchase price + provisioned kW x PER_KW_4YR) from search/evaluator.py with every memory $/GB x x (price_shock), or with
the seller's margin m on the chip and in-package memory (inputs silicon_margin, as tools/exp45_margin_c.py). Valid because
price_shock and the margin change cost only: checked here, every per-case steady ratio moves by the same factor C4(1)/C4(x).
Variant "b300_hbm_follows": the B300's 2,304 GB of HBM3E follows the same price change at cost (no GPU-maker margin on it).
Output: results/PHASE7/spec_price.json   Run: python3 -B tools/phase7_spec_price.py
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402
from run_exp02 import GPU_PRICE  # noqa: E402
import exp43_analyze as A  # noqa: E402  (switches the evaluator to v5.6 at import; restored to v5.7 next line)
E.ENERGY_ON_PROVISIONED, E.JOINT_PERIMETER = True, True

OUT = ROOT / "results/PHASE7/spec_price.json"
FAMS = ("hbm4", "hbm3e", "gddr7_fanout")
B300_HBM_GB = 8 * 288          # [vendor spec] HGX B300: 8 GPUs x 288 GB HBM3E
GRID = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0)
MARGINS = (0.0, 0.25, 0.5, 0.6, 0.65, 0.75)


def c4(r):
    return r["price_usd"] + r["power_kw_provisioned"] * E.PER_KW_4YR


def gpu_c4(x, follows):
    base = GPU_PRICE["mid"] + E.GPU_KW * E.PER_KW_4YR
    return base + (B300_HBM_GB * HBM3E_USD_PER_GB * (x - 1) if follows else 0.0)


def standing():
    """Each family's standing ratios with drafts on both sides, margin 0.5, today's memory prices."""
    q = json.loads((ROOT / "results/EXP57/applied.json").read_text())["families"]
    ll = json.loads((ROOT / "results/EXP63/llama50_spec.json").read_text())["cells"]
    rc = json.loads((ROOT / "results/PHASE7/rack_carryover.json").read_text())["designs"]
    hook = [json.loads(l) for l in (ROOT / "results/EXP44/hook/hook.jsonl").read_text().splitlines() if l.strip()]
    out = {}
    for fam in FAMS:
        d = rc[fam]["design"]
        r1 = [h["corrected_r1"] for h in hook if h.get("design") == d and h.get("corrected_r1")]
        w = {"r1_traffic": dict(lo=r1[0], hi=r1[0], note="EXP44 hook corrected_r1 (MTP both sides)")}
        for tr, name in (("bltraceA", "qwen3_chat"), ("blcoder", "qwen3_coding")):
            v = q[fam][tr]
            w[name] = dict(lo=v["gpu_favourable_r1"], hi=v["primary"], chassis_favourable=v["chassis_favourable"],
                           note="EXP60 range: R1-factor bound .. Qwen same-layout primary")
        for u in (35, 50):
            for tr, name in (("bltraceA", "chat"), ("blcoder", "coding")):
                cs = [v for k, v in ll.items() if k.startswith(f"{fam}|{tr}|u{u}|")]
                c = ll[f"{fam}|{tr}|u{u}|a0.708"]
                w[f"llama_{name}_u{u}"] = dict(lo=min(x["bound_spec"] for x in cs), hi=max(x["central_spec"] for x in cs),
                                               bound_a0708=c["bound_spec"], central_a0708=c["central_spec"],
                                               note="EXP63: R1-uplift bound .. Llama-calibrated, alpha 0.6-0.8")
        out[fam] = dict(design=d, workloads=w)
    return out


def scored(d, x=1.0, m=None):
    if m is None:
        return E.score(copy.deepcopy(d), cases=E.SEARCH, price_shock=x)
    def margin(I, m=m):
        I["silicon"]["silicon_margin"]["mid"] = m
    with A.patched(inputs=margin):
        return E.score(copy.deepcopy(d), cases=E.SEARCH, price_shock=x)


def break_even(f, lo, hi, it=40):
    """x in [lo, hi] where f(x) = 1, f monotone; None if no crossing."""
    flo, fhi = f(lo), f(hi)
    if (flo - 1) * (fhi - 1) > 0:      # no crossing in range: say which side the whole range is on
        return f"above 1 over {lo}-{hi}" if flo > 1 else f"below 1 over {lo}-{hi}"
    for _ in range(it):
        mid = (lo + hi) / 2
        if (f(mid) - 1) * (flo - 1) > 0:
            lo, flo = mid, f(mid)
        else:
            hi = mid
    return round((lo + hi) / 2, 3)


def main():
    global HBM3E_USD_PER_GB
    rc = json.loads((ROOT / "results/PHASE7/rack_carryover.json").read_text())["designs"]
    _, I = E.build_design(E.validate(rc["hbm4"]["design"]), "mid")   # the hbm3e entry is untouched by an hbm4 build
    HBM3E_USD_PER_GB = I["memory"]["hbm3e"]["usd_per_gb"]["mid"]
    st = standing()
    res = dict(method=__doc__, hbm3e_usd_per_gb_mid=HBM3E_USD_PER_GB, families={})
    for fam, s in st.items():
        d = E.validate(s["design"])
        base = scored(d)
        c1 = c4(base)
        rows, check = {}, {}
        cache = {}

        def k_price(x):
            if x not in cache:
                cache[x] = scored(d, x)
            return c1 / c4(cache[x])
        for x in GRID:
            k = k_price(x)
            r = cache[x]
            dev = max(abs(r[key] / base[key] / k - 1) for key in base if key.startswith("ratio_") and base[key])
            check[str(x)] = dict(cost_factor=round(k, 4), max_case_deviation=round(dev, 5), price_usd=r["price_usd"])
            rows[str(x)] = round(k, 4)
        mcache = {}

        def k_margin(m):
            if m not in mcache:
                mcache[m] = scored(d, 1.0, m)
            return c1 / c4(mcache[m])
        margins = {str(m): round(k_margin(m), 4) for m in MARGINS}
        # sanity: margin 0.5 reproduces the base
        assert abs(k_margin(0.5) - 1) < 1e-6, (fam, k_margin(0.5))
        fam_out = dict(c4_usd=round(c1), price_usd=base["price_usd"], power_kw_provisioned=base["power_kw_provisioned"],
                       price_check=check, margin_cost_factor=margins, workloads={})
        g1 = gpu_c4(1.0, False)
        for wk, v in s["workloads"].items():
            row = dict(standing=v)
            for end in ("lo", "hi"):
                r0 = v[end]
                row[f"price_break_even_{end}"] = break_even(lambda x: r0 * k_price(round(x, 4)), 0.02, 4.0)
                row[f"price_break_even_{end}_b300_hbm_follows"] = break_even(
                    lambda x: r0 * k_price(round(x, 4)) * gpu_c4(round(x, 4), True) / g1, 0.02, 4.0)
                row[f"margin_break_even_{end}"] = break_even(lambda m: r0 * k_margin(round(m, 4)), 0.0, 0.8)
                row[f"at_price_{end}"] = {str(x): round(r0 * k_price(x), 3) for x in GRID}
                row[f"at_margin_{end}"] = {str(m): round(r0 * k_margin(m), 3) for m in MARGINS}
            fam_out["workloads"][wk] = row
            print(fam, wk, round(v["lo"], 3), round(v["hi"], 3), "x*", row["price_break_even_lo"], row["price_break_even_hi"],
                  "x*(B300 follows)", row["price_break_even_lo_b300_hbm_follows"], row["price_break_even_hi_b300_hbm_follows"],
                  "m*", row["margin_break_even_lo"], row["margin_break_even_hi"], flush=True)
        res["families"][fam] = fam_out
        OUT.write_text(json.dumps(res, indent=1, default=float))
        print(fam, "cost factor", rows, "margin", margins,
              "max case deviation", max(c["max_case_deviation"] for c in check.values()), flush=True)


if __name__ == "__main__":
    main()
