"""EXP72 addendum, step 2 (2026-12-15): re-optimise the A2-reviewed arm with the second switch layer priced into every box.
Each box's switch carries chips x lanes device lanes + 8 GPU x16 ports; beyond one 32-port, 256-lane chip it pays
(T) +2 x 128 lanes (tapered: uplinks sized to the GPU side) or (C) a non-blocking leaf-spine of whole chips, at the arm's
per-lane price and power, with OEM margin and PSU/cooling as model/chassis.py. Same grid, Pareto pruning and cases as
tools/exp72_cxl_kv_tier.py; output results/EXP72/ports_{T,C}/cases."""
from __future__ import annotations
import json, math, pathlib, shutil, sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import exp72_cxl_kv_tier as X  # noqa: E402

GPU_PORTS, GPU_LANES, CHIP_PORTS, CHIP_LANES = 8, 128, 32, 256


def extra_lanes(chips: int, lanes: int, variant: str) -> int:
    ports, tot = chips + GPU_PORTS, chips * lanes + GPU_LANES
    if ports <= CHIP_PORTS and tot <= CHIP_LANES:
        return 0
    if variant == "T":
        return 2 * GPU_LANES
    leaves = math.ceil(ports / (CHIP_PORTS // 2))
    spines = math.ceil(leaves * (CHIP_PORTS // 2) / CHIP_PORTS)
    return CHIP_LANES * (leaves + spines) - tot


def patch(variant: str):
    X.setup("cxl_attach_review")
    import model.chassis as Ch
    import exp71_cxl_nmp as E71
    import run_exp21 as R
    I3 = Ch.load_inputs(3)
    orig = Ch.build

    def build(d, scen, I, *a, **k):
        b = orig(d, scen, I, *a, **k)
        if b is None:
            return b
        e = extra_lanes(d.chips, d.lanes, variant)
        if e:
            w = e * E71.CXL["w"][scen]
            margin = 1 + I3["system"]["oem_margin"][scen]
            b["price_usd"] += (e * E71.CXL["usd"][scen] + w * I3["system"]["psu_cooling_usd_per_w"][scen]) * margin
            b["power_w"] += w
            b["extra_switch_lanes"] = e
        return b
    Ch.build = build
    R.OUT = X.OUT / f"ports_{variant}"


def _init(variant):
    patch(variant)
    import run_exp21 as R
    R._init()


def _case(args):
    import run_exp21 as R
    return R.case(args)


def run(variant: str, workers: int):
    import run_exp21 as R
    patch(variant)
    out = X.OUT / f"ports_{variant}"
    (out / "cases").mkdir(parents=True, exist_ok=True)
    if not (out / "adversarial_eta.json").exists():
        shutil.copy(X.OUT / "adversarial_eta.json", out / "adversarial_eta.json")
    jobs = [(mk, prec, isl, X.U, s) for mk, prec, isl in R.WORKLOADS for s in X.SETTINGS]
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(variant,)) as ex:
        for r in ex.map(_case, jobs, chunksize=4):
            print(variant, r["model"], r["isl"], r["setting"], r["ratio_4yr"] and round(r["ratio_4yr"], 3),
                  (r["best"] or {}).get("design"), flush=True)


if __name__ == "__main__":
    for v in [a for a in sys.argv[1:] if a in ("T", "C")] or ["T", "C"]:
        run(v, 3)
