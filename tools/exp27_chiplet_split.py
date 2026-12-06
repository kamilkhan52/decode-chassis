#!/usr/bin/env python3
"""EXP27: Chiplet Actuary (pinned, unedited) cost of splitting the EXP14 survivor's logic die.

Prereg: experiments/EXP27_chiplet_split_survivor.md (b22b43b). Each process variant runs in its own
run directory because upstream reads parameter.ini from the working directory at import time.
Rerun: python3 -B tools/exp27_chiplet_split.py   (uses ext/exp27-venv, Python 3.12 + pandas 2.2.3)
"""
import configparser
import json
import math
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CA = os.path.join(REPO, "ext", "chiplet_actuary")
RUN = os.path.join(REPO, "ext", "exp27-run")
PY = os.path.join(REPO, "ext", "exp27-venv", "bin", "python")
OUT = os.path.join(REPO, "results", "EXP27")
PIN = "42dd5deeec2b2f2daf13b1f3ac6042df2d4e3b62"

CIRCUIT_MM2 = 699.0          # survivor logic circuitry [model, EXP18]
EDGE_NEED_MM = 110.32        # usable edge needed (48 memory links + chip links) [model, EXP18]
USABLE = 0.85                # usable perimeter fraction [estimate, chassis_inputs_v3]
MAX_DIE = 800.0
EVAL_DIE_MM2 = 648.1         # die area the evaluator priced for this survivor [model, c3b1c4e]
S0, C4Y, BOX_PER_PKG_USD = 0.7391, None, None   # filled from results/EXP14/s3_best_survivor.json
BOXES = 5000

# AMD Rome chart, ISSCC 2020 paper 2.2 slide 22, normalized die cost (64-core chiplet = 1).
AMD_VISUAL = {"16": (0.67, 1.19), "24": (0.71, 1.39), "32": (0.76, 1.65), "48": (0.88, 1.90), "64": (1.00, None)}
AMD_PIXEL = {"16": (0.657, 1.200), "24": (0.686, 1.400), "32": (0.743, 1.657), "48": (0.886, 1.914), "64": (1.0, None)}

WORKER = r'''
import json, math, sys
import exploration as ex
from chiplet_actuary import module, chip, package
args = json.loads(sys.argv[1])
out = {}
if args.get("amd"):
    c = ex.AMD_cost()
    out["amd"] = {k: {"chiplet": float(c.loc[k, "mcm raw chips"] + c.loc[k, "mcm defect chips"]),
                      "monolithic": float(c.loc[k, "soc raw chips"] + c.loc[k, "soc defect chips"]),
                      "chiplet_pkg": float(c.loc[k, "mcm packaging"]), "mono_pkg": float(c.loc[k, "soc packaging"])}
                  for k in c.index}
node = "5"
def pkg_cost(p):
    re = p.cost_RE()
    return {"re_total": float(sum(re)), "re_parts": [float(x) for x in re], "nre": float(p.NRE()),
            "die_yield": [float(ch.die_yield()) for ch in p.chips]}
res = {}
base = package.OS("eval_die", {chip.Chip("mono648", node, {module.Module("logic648", node, args["eval_die"]): 1}): 1})
res["evaluator_die_OS"] = pkg_cost(base)
mono = package.OS("mono", {chip.Chip("mono1053", node, {module.Module("logic1053", node, 1053.0): 1}): 1})
res["monolithic_1053_OS"] = pkg_cost(mono)
for n, side_area in args["splits"]:
    logic = module.Module(f"logic_{n}", node, args["circuit"] / n)
    for kind in ("OS", "FO", "SI"):
        # each chiplet is the circuitry share plus D2D PHY; pad with an inert module to the edge-driven area
        d2d_mm2 = args["d2d_frac"] * args["circuit"] / n
        ch = chip.Chiplet(logic, d2d_mm2)
        pad = side_area - ch.area
        if pad > 0.5:
            filler = module.Module(f"edge_pad_{n}", node, pad)
            ch = chip.Chip(f"chiplet_{n}", node, {logic: 1, module.D2D("d2d_" + node, node): d2d_mm2, filler: 1})
        P = {"OS": package.OS, "FO": package.FO, "SI": package.SI}[kind]
        p = P(f"split{n}_{kind}", {ch: n})
        r = pkg_cost(p)
        r["chiplet_mm2"] = float(ch.area)
        res[f"split{n}_{kind}_{side_area:.0f}"] = r
out["cases"] = res
print(json.dumps(out))
'''


def write_ini(dirpath, wafer, d0):
    os.makedirs(dirpath, exist_ok=True)
    cp = configparser.ConfigParser()
    cp.read(os.path.join(CA, "parameter.ini"))
    if wafer is not None:
        cp.set("5", "wafer_cost", str(wafer))
        cp.set("5", "defect_density", str(d0))
    with open(os.path.join(dirpath, "parameter.ini"), "w") as f:
        cp.write(f)


def geometry(d2d_frac):
    """Edge-driven chiplet areas for square chiplets; sides facing siblings carry no external I/O."""
    rows = []
    for n, layout, ext_sides in ((2, "1x2", 6), (4, "2x2", 8), (4, "1x4", 10)):
        circ = CIRCUIT_MM2 * (1 + d2d_frac) / n
        a_edge = EDGE_NEED_MM / (USABLE * ext_sides)      # side length for edge
        a = max(math.sqrt(circ), a_edge)
        rows.append({"n": n, "layout": layout, "side_mm": a, "chiplet_mm2": a * a, "total_mm2": n * a * a,
                     "binding": "edge" if a_edge > math.sqrt(circ) else "circuitry",
                     "external_usable_edge_mm": USABLE * ext_sides * a, "fits_800": a * a <= MAX_DIE,
                     "row_length_mm": a * (n if layout.startswith("1x") else 2)})
    return rows


def main():
    head = subprocess.run(["git", "-C", CA, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", CA, "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    assert head == PIN, head
    s3 = json.load(open(os.path.join(REPO, "results", "EXP14", "s3_best_survivor.json")))
    a300 = s3["extra_substrate_cost"]["+$300 per package"]
    box_per_pkg = a300["purchase_price_adder_usd"] / 300.0
    c4y = a300["purchase_price_adder_usd"] * a300["score"] / (S0 - a300["score"])
    mid_nre_box = 330e6 / BOXES

    variants = {"upstream_5nm": (None, None), "ours_low": (16500, 0.07), "ours_mid": (18500, 0.10),
                "ours_high": (21000, 0.15)}
    out = {"experiment": "EXP27", "prereg_commit": "b22b43b", "chiplet_actuary_commit": head,
           "checkout_dirty": bool(dirty), "inputs": {"circuit_mm2": CIRCUIT_MM2, "edge_need_mm": EDGE_NEED_MM,
           "usable_fraction": USABLE, "evaluator_die_mm2": EVAL_DIE_MM2, "boxes": BOXES,
           "box_adder_per_package_usd": box_per_pkg, "four_year_cost_usd": c4y},
           "variants": {}}
    for d2d in (0.05, 0.10, 0.20):
        out.setdefault("geometry", {})[f"d2d_{d2d}"] = geometry(d2d)
    for vname, (w, d0) in variants.items():
        rd = os.path.join(RUN, vname)
        write_ini(rd, w, d0)
        out["variants"][vname] = {}
        for d2d in (0.05, 0.10, 0.20):
            geo = geometry(d2d)
            splits = sorted({(g["n"], round(g["chiplet_mm2"], 1)) for g in geo})
            args = {"amd": vname == "upstream_5nm" and d2d == 0.10, "eval_die": EVAL_DIE_MM2,
                    "circuit": CIRCUIT_MM2, "d2d_frac": d2d, "splits": splits}
            env = dict(os.environ, PYTHONPATH=CA)
            r = subprocess.run(["nice", PY, "-B", "-c", WORKER, json.dumps(args)], cwd=rd, env=env,
                               capture_output=True, text=True)
            if r.returncode:
                sys.exit(r.stderr)
            res = json.loads(r.stdout)
            if "amd" in res:
                out["amd_anchor"] = res["amd"]
            base = res["cases"]["evaluator_die_OS"]
            for k, v in res["cases"].items():
                dre = v["re_total"] - base["re_total"]
                dnre = v["nre"] - base["nre"]
                v["delta_re_per_package_usd"] = dre
                v["delta_nre_usd"] = dnre
                add = box_per_pkg * dre + dnre / BOXES
                v["score"] = S0 * c4y / (c4y + add)
                v["score_with_mid_nre_5000"] = S0 * c4y / (c4y + add + mid_nre_box)
            out["variants"][vname][f"d2d_{d2d}"] = res["cases"]

    # anchor comparison
    amd = out["amd_anchor"]
    anc = {}
    for k in ("16", "24", "32", "48"):
        t = amd[k]["monolithic"] / amd[k]["chiplet"]
        anc[k] = {"tool_ratio": t,
                  "amd_visual_ratio": AMD_VISUAL[k][1] / AMD_VISUAL[k][0],
                  "amd_pixel_ratio": AMD_PIXEL[k][1] / AMD_PIXEL[k][0]}
        anc[k]["error_vs_pixel"] = t / anc[k]["amd_pixel_ratio"] - 1
        anc[k]["error_vs_visual"] = t / anc[k]["amd_visual_ratio"] - 1
    out["anchor_comparison"] = anc
    out["anchor_gate"] = {"cores_compared": ["32", "48"],
                          "deviation": "prereg named 32 and 64 cores; AMD's chart has no 64-core monolithic bar, so 48 is the largest comparable point",
                          "pass": all(abs(anc[k][e]) <= 0.20 for k in ("32", "48") for e in ("error_vs_pixel", "error_vs_visual")),
                          "independence_caveat": "Chiplet Actuary's paper used this AMD comparison to validate the model, so the anchor shows faithful reproduction, not transfer to an N4-class accelerator split"}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "analysis.json"), "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps(anc, indent=0))
    print("gate", out["anchor_gate"]["pass"], "dirty", bool(dirty), "C4y", round(c4y), "box/pkg", round(box_per_pkg, 2))
    for g in out["geometry"]["d2d_0.1"]:
        print(g)
    for vname in variants:
        cases = out["variants"][vname]["d2d_0.1"]
        for k, v in cases.items():
            print(f"{vname:13s} {k:22s} RE ${v['re_total']:7.0f} dRE ${v['delta_re_per_package_usd']:6.0f} "
                  f"dNRE ${v['delta_nre_usd']/1e6:6.1f}M score {v['score']:.3f} midNRE {v['score_with_mid_nre_5000']:.3f}")


if __name__ == "__main__":
    main()
