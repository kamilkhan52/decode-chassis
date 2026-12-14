"""EXP71 (preregistered 13 Dec 23:22 PT, experiments/EXP71_cxl_nmp_cpuless_chassis.md): plain grid of a CPU-less chassis of CXL
near-memory-processing devices (LPDDR5X behind each device's controller) under four arms of box and fabric inputs.
Inputs are overridden by patching model.chassis.load_inputs inside each worker; nothing in the evaluator or input files changes.
Run: nice python3 -B tools/exp71_cxl_nmp.py [arm ...]     Output: results/EXP71/grid_<arm>.jsonl (resumable), then
     python3 -B tools/exp71_cxl_nmp.py --analyze          → results/EXP71/analysis.json
"""
from __future__ import annotations

import copy
import itertools
import json
import multiprocessing as mp
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP71"

HOST = {"cpuless": dict(usd=dict(low=4700, mid=7500, high=26300), w=dict(low=185, mid=360, high=1360))}
CXL = dict(lane_gbs=7.56, usd=dict(low=9, mid=17, high=33), w=dict(low=0.19, mid=0.375, high=0.625))
ARMS = {"as_is": dict(host=None, cxl=False, fabrics=("switch",)),
        "cpuless": dict(host="cpuless", cxl=False, fabrics=("switch",)),
        "cpuless_cxl": dict(host="cpuless", cxl=True, fabrics=("switch",)),
        "cpuless_direct": dict(host="cpuless", cxl=True, fabrics=("torus2d", "fullmesh_groups"))}
GRID = dict(units_per_chip=(16, 32, 48, 64), capacity_gb_per_unit=(2, 4, 8, 16),
            flop_per_byte=(10.0, 15.0, 30.0, 60.0, 120.0, 200.0, 300.0, 500.0), serdes_lanes=(4, 8, 16, 32),
            chips=(4, 8, 12, 16, 24, 32, 48, 64))


def patch(arm: str, lpddr_usd: dict | None = None):
    """Install the arm's inputs (idempotent per process)."""
    import model.chassis as Ch
    if not hasattr(Ch, "_load_inputs_orig"):
        Ch._load_inputs_orig = Ch.load_inputs
    a = ARMS[arm]

    def load(version=2):
        I = copy.deepcopy(Ch._load_inputs_orig(version))
        if a["host"]:
            for s in ("low", "mid", "high"):
                I["system"]["host_usd"][s] = HOST[a["host"]]["usd"][s]
                I["system"]["host_w"][s] = HOST[a["host"]]["w"][s]
        if a["cxl"]:
            F = I["fabric"]
            F["lane_gbs"] = CXL["lane_gbs"]
            for s in ("low", "mid", "high"):
                F["switch_usd_per_lane"][s] = CXL["usd"][s]
                F["switch_w_per_lane"][s] = CXL["w"][s]
        if lpddr_usd:
            for s in ("low", "mid", "high"):
                I["memory"]["lpddr5x"]["usd_per_gb"][s] = lpddr_usd[s]
        return I
    Ch.load_inputs = load


def designs(arm):
    for fab in ARMS[arm]["fabrics"]:
        for u, c, f, l, n in itertools.product(*GRID.values()):
            d = dict(memory="lpddr5x", pin_rate_gbps=9.6, capacity_gb_per_unit=c, units_per_chip=u, serdes_lanes=l, chips=n,
                     flop_per_byte=f)
            if fab != "switch":
                d["fabric"] = fab
            yield d


def score_both(d, spec_only=False):
    from search import evaluator as E
    out = dict(design=d)
    try:
        v = E.validate(dict(d))
    except Exception as e:                                   # noqa: BLE001
        return dict(design=d, error=str(e)[:120])
    for lab, on in (("v57", False), ("v58", True)):
        E.SPEC_ALPHA = dict(E.SPEC_DEFAULT) if on else None
        try:
            r = E.score(v)
        except Exception as e:                               # noqa: BLE001
            out[lab] = dict(error=str(e)[:160])
            continue
        out[lab] = {k: x for k, x in r.items() if k.startswith("ratio_") or k in
                    ("combined_score", "price_usd", "power_kw", "power_kw_provisioned", "bandwidth_tbs", "capacity_tb", "die_mm2",
                     "feasible_unfavourable", "error")}
    E.SPEC_ALPHA = None
    return out


def _work(args):
    arm, d = args
    patch(arm)
    return score_both(d)


def run(arm):
    p = OUT / f"grid_{arm}.jsonl"
    done = set()
    if p.exists():
        done = {json.dumps(json.loads(x)["design"], sort_keys=True) for x in p.read_text().splitlines() if x.strip()}
    todo = [(arm, d) for d in designs(arm) if json.dumps(d, sort_keys=True) not in done]
    print(arm, "todo", len(todo), "done", len(done), flush=True)
    with mp.get_context("spawn").Pool(4) as pool, open(p, "a") as f:
        for i, r in enumerate(pool.imap_unordered(_work, todo, chunksize=16)):
            f.write(json.dumps(r, default=float) + "\n")
            if i % 500 == 0:
                f.flush()
                print(arm, i, flush=True)


def best(arm, key="v57", filt=lambda d: True):
    rows = [json.loads(x) for x in (OUT / f"grid_{arm}.jsonl").read_text().splitlines() if x.strip()]
    rows = [r for r in rows if key in r and r[key].get("combined_score") and filt(r["design"])]
    return max(rows, key=lambda r: r[key]["combined_score"], default=None), len(rows)


def analyze():
    out = {}
    for arm in ARMS:
        if not (OUT / f"grid_{arm}.jsonl").exists():
            continue
        a = {}
        for key in ("v57", "v58"):
            b, n = best(arm, key)
            a[key] = dict(best=b, scored=n)
            for cap in GRID["capacity_gb_per_unit"]:
                bb, _ = best(arm, key, lambda d, cap=cap: d["capacity_gb_per_unit"] == cap)
                a[key][f"best_cap{cap}"] = bb and dict(design=bb["design"], **bb[key])
            for f in GRID["flop_per_byte"]:
                bb, _ = best(arm, key, lambda d, f=f: d["flop_per_byte"] == f)
                a[key][f"best_fpb{f:g}"] = bb and dict(design=bb["design"], score=bb[key]["combined_score"])
            bb, _ = best(arm, key, lambda d: d["units_per_chip"] == 64 and d["capacity_gb_per_unit"] == 8)
            a[key]["best_512gb_device"] = bb and dict(design=bb["design"], **bb[key])
        out[arm] = a
        b = a["v57"]["best"]
        print(arm, "v57", b and (round(b["v57"]["combined_score"], 4), b["design"]), "| v58",
              a["v58"]["best"] and (round(a["v58"]["best"]["v58"]["combined_score"], 4), a["v58"]["best"]["design"]), flush=True)
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if "--analyze" in sys.argv:
        analyze()
    else:
        for arm in [a for a in sys.argv[1:] if a in ARMS] or list(ARMS):
            run(arm)
        analyze()
