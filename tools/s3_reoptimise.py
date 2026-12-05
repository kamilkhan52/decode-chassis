"""S3: re-optimise the custom-DRAM-die family under robustness constraints (a sensitivity grid, not a search).

EXP10's best design sits on two edges at once: die-to-die edge density at the envelope top (1.79 Tb/s/mm, UCIe-S at
32 GT/s) and provisioned power at 13.97 of 14 kW. Moving one input to its typical value makes it infeasible, which says
nothing about whether the *family* survives: a re-sized design might. This grid answers that. It scores every point
with the unchanged search evaluator (mid inputs, provisioning rule) and records whether the point is still buildable
under all-unfavourable technology inputs, then reports the best point under each constraint set:

  as searched           - any point the evaluator accepts;
  typical edge          - die-to-die edge density at most the envelope's typical value for the package class;
  robust                - also buildable under all-unfavourable technology inputs (feasible_unfavourable);
  robust + typical edge - both.

For each best point it also applies S3 adders the search model lacks (all [estimate], docs/lit/G):
  * package yield with N DRAM dies at known-good-die assembly yield y per die (0.999 / 0.997 / 0.99): this replaces
    v4.2's built-in mid yield, because chips and memory already carry that assembly charge;
  * refresh above 85 C: bandwidth loss 1 / 2 / 5 % (d-Matrix holds < 1.4 % at 8x refresh; DDR5 doubles refresh > 85 C);
  * DRAM background power 0.05 / 0.10 / 0.20 W per die (standby plus refresh), checked against the provisioning margin;
  * custom-die price premium 2x and 3x over commodity $/Gb (docs/lit/G: 1.5-3x plausible; the evaluator uses
    1.1 / 1.25 / 1.5), by re-scoring with device.PREMIUM changed.

Usage: nice python3 -B tools/s3_reoptimise.py OUT_DIR [--workers 2]   (v4 grid: results/S3/reopt_v4; the v3 grid in
results/S3/reopt was stopped at 348 of 1,920 columns when the column-path gap was found)
Writes OUT_DIR/grid.jsonl incrementally (reruns skip finished points) and OUT_DIR/summary.json.
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
import math
import pathlib
import sys
from multiprocessing import Pool

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

STD_EDGE = (0.9, 1.79)              # standard package: typical, envelope top
ADV_EDGE = (5.27,)                  # advanced package: typical
CAPS = (32,)
# Evaluator v4: per-die bandwidth is capped by the column path (search/device.py COLUMN_PATH), so each density is
# paired with its class's maximum bandwidth (a lower bandwidth only adds dies for the same GB/s).
DEV_PAIRS = ((0.565, 51.2), (0.431, 51.2), (0.25, 120.0), (0.213, 120.0), (0.198, 150.0), (0.17, 150.0))
UNITS = (16, 32, 48, 64)
FPB = (150, 320)
CHIPS = (4, 6, 8, 10, 12, 14, 16, 20, 24, 32, 40, 48)
LANES = 24
TYPICAL_EDGE = {"standard": 0.9, "advanced": 5.27}

KGD = dict(low=0.999, mid=0.997, high=0.99)
REFRESH = dict(low=0.01, mid=0.02, high=0.05)
BG_W = dict(low=0.05, mid=0.10, high=0.20)


def design(pkg, edge, cap, dens, bw, units, fpb, chips):
    return {"memory": "custom_dram",
            "device": {"package": pkg, "die_capacity_gbit": cap, "bit_density_gbit_mm2": dens,
                       "bandwidth_per_die_gbs": bw, "d2d_tbps_per_mm": edge},
            "units_per_chip": units, "flop_per_byte": fpb, "serdes_lanes": LANES, "chips": chips}


def key(d):
    v = d["device"]
    return (f"{v['package']}|{v['d2d_tbps_per_mm']}|{v['die_capacity_gbit']}|{v['bit_density_gbit_mm2']}|"
            f"{v['bandwidth_per_die_gbs']}|{d['units_per_chip']}|{d['flop_per_byte']}|{d['chips']}")


def run_column(args):
    """Score one (device, units, flop_per_byte) column over chips ascending; stop after the provisioning rule or
    another hard limit fails twice in a row once a feasible point was seen (power and area grow with chips)."""
    pkg, edge, cap, dens, bw, units, fpb = args
    from search import evaluator as E
    out, seen_ok, fails = [], False, 0
    for n in CHIPS:
        d = design(pkg, edge, cap, dens, bw, units, fpb, n)
        try:
            v = E.validate(d)
        except Exception as e:  # noqa: BLE001
            out.append(dict(key=key(d), design=d, score=0.0, error=str(e)[:120]))
            return out                                      # device-level failure: same for every chip count
        r = E.score(v)
        out.append(dict(key=key(d), design=d, score=r["combined_score"], error=r.get("error", "")[:160],
                        feasible_unfavourable=r.get("feasible_unfavourable", False),
                        power_kw_provisioned=r.get("power_kw_provisioned"), die_mm2=r.get("die_mm2"),
                        price_usd=r.get("price_usd"), capacity_tb=r.get("capacity_tb"),
                        bandwidth_tbs=r.get("bandwidth_tbs")))
        if r["combined_score"] > 0:
            seen_ok, fails = True, 0
        elif seen_ok or "power" in r.get("error", ""):
            fails += 1
            if fails >= 2 or "power" in r.get("error", ""):
                break
    return out


def columns():
    cols = []
    for pkg, edges in (("standard", STD_EDGE), ("advanced", ADV_EDGE)):
        for edge, cap, (dens, bw), units, fpb in itertools.product(edges, CAPS, DEV_PAIRS, UNITS, FPB):
            cols.append((pkg, edge, cap, dens, bw, units, fpb))
    return cols


def adders(d: dict) -> dict:
    """Apply the S3 adders to one design; return score per scenario (low/mid/high) and premium 2x / 3x."""
    from search import evaluator as E
    import search.device as D
    v = E.validate(d)
    base = E.score(v)
    b, I = E.build_design(v, "mid")
    n_dies = v["units_per_chip"]
    margin = b["price_usd"] / b["bom_usd"]
    pkg_usd = b["parts"]["chips"] + b["parts"]["memory"]
    prov_w = E.provisioned_power_w(v)
    out = dict(base=base["combined_score"])
    base_yield = D.ATTACH_YIELD["mid"] ** n_dies
    for s in ("low", "mid", "high"):
        y = KGD[s] ** n_dies
        d_price = pkg_usd * (base_yield / y - 1) * margin
        bg_w = BG_W[s] * n_dies * v["chips"]
        # ratio = tok/s / (price + kW * PER_KW_4YR); scale tok/s by (1 - refresh), cost by the adders
        cost0 = b["price_usd"] + b["power_w"] / 1e3 * E.PER_KW_4YR
        cost1 = cost0 + d_price + bg_w / 1e3 * E.PER_KW_4YR
        f = (1 - REFRESH[s]) * cost0 / cost1
        feasible = prov_w + bg_w <= I["envelope"]["power_w"]
        out[s] = dict(package_yield=round(y, 3), price_adder_usd=round(d_price), background_w=round(bg_w),
                      factor=round(f, 4), score=round(base["combined_score"] * f, 4),
                      within_provisioning=feasible, provisioned_kw_with_background=round((prov_w + bg_w) / 1e3, 2))
    saved = dict(D.PREMIUM)
    try:
        for p in (2.0, 3.0):
            D.PREMIUM.update(low=p, mid=p, high=p)
            out[f"premium_{p:.0f}x"] = E.score(v)["combined_score"]
    finally:
        D.PREMIUM.clear()
        D.PREMIUM.update(saved)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    gl = out / "grid.jsonl"
    done = set()
    if gl.exists():
        for line in gl.read_text().splitlines():
            r = json.loads(line)
            done.add(tuple(r["col"]))
    todo = [c for c in columns() if tuple(c) not in done]
    print(f"{len(columns())} columns, {len(todo)} to do", flush=True)
    with Pool(a.workers) as pool, gl.open("a") as f:
        for i, (col, res) in enumerate(zip(todo, pool.imap(run_column, todo, chunksize=4))):
            f.write(json.dumps(dict(col=list(col), points=res)) + "\n")
            f.flush()
            if i % 200 == 0:
                print(f"{i}/{len(todo)}", flush=True)
    summarise(out)


def summarise(out: pathlib.Path):
    pts = []
    for line in (out / "grid.jsonl").read_text().splitlines():
        pts += [p for p in json.loads(line)["points"] if p["score"] > 0]
    typ = lambda p: p["design"]["device"]["d2d_tbps_per_mm"] <= TYPICAL_EDGE[p["design"]["device"]["package"]] + 1e-9
    rob = lambda p: p.get("feasible_unfavourable")
    sets = {"as searched": lambda p: True, "typical edge": typ, "robust": rob,
            "robust + typical edge": lambda p: typ(p) and rob(p)}
    summ = dict(n_feasible=len(pts), best={})
    for name, ok in sets.items():
        c = sorted((p for p in pts if ok(p)), key=lambda p: -p["score"])
        if not c:
            summ["best"][name] = None
            continue
        b = c[0]
        summ["best"][name] = dict(score=b["score"], design=b["design"], die_mm2=b["die_mm2"],
                                  power_kw_provisioned=b["power_kw_provisioned"], price_usd=b["price_usd"],
                                  capacity_tb=b["capacity_tb"], bandwidth_tbs=b["bandwidth_tbs"],
                                  feasible_unfavourable=b.get("feasible_unfavourable"),
                                  adders=adders(b["design"]), top5=[(p["score"], p["key"]) for p in c[:5]])
    (out / "summary.json").write_text(json.dumps(summ, indent=1))
    for name, b in summ["best"].items():
        if b is None:
            print(f"{name:24s} none feasible")
            continue
        ad = b["adders"]
        print(f"{name:24s} {b['score']:.3f}  adders low/mid/high {ad['low']['score']:.3f}/{ad['mid']['score']:.3f}/"
              f"{ad['high']['score']:.3f}  premium 2x {ad['premium_2x']:.3f} 3x {ad['premium_3x']:.3f}  "
              f"die {b['die_mm2']} mm2  prov {b['power_kw_provisioned']} kW  {b['design']}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--summarise":
        summarise(pathlib.Path(sys.argv[2]))
    else:
        main()
