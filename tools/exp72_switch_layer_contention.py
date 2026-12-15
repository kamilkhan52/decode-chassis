"""EXP72 addendum, step 3 (2026-12-15): step 2's tapered (T) arm on Llama-70B 8k, with the tapered layout's extra switch hop
(+delta per GPU<->box crossing) and leaf-uplink contention (network bandwidth time x f) charged in every box that needs the
second switch layer. Usage: exp72_switch_layer_contention.py F [DELTA_US]. Output results/EXP72/ports_TX_f{F}/cases."""
from __future__ import annotations
import pathlib, shutil, sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import exp72_cxl_kv_tier as X  # noqa: E402
import exp72_switch_layer_reopt as P  # noqa: E402


def patch(f: float, delta: float):
    P.patch("T")
    import model.split_decode as SD
    import run_exp21 as R
    orig = SD.best_split

    def best_split(tables, b, model_key, ctx, ctx_max, tpot, N, st, *a, **k):
        if b.get("extra_switch_lanes"):
            st = replace(st, lat=st.lat + delta, eta_net=st.eta_net / f)
        return orig(tables, b, model_key, ctx, ctx_max, tpot, N, st, *a, **k)
    SD.best_split = best_split
    R.OUT = X.OUT / f"ports_TX_f{f:g}"


def _init(f, delta):
    patch(f, delta)
    import run_exp21 as R
    R._init()


def _case(args):
    import run_exp21 as R
    return R.case(args)


def run(f: float, delta: float, workers: int = 3):
    import run_exp21 as R
    patch(f, delta)
    out = X.OUT / f"ports_TX_f{f:g}"
    (out / "cases").mkdir(parents=True, exist_ok=True)
    if not (out / "adversarial_eta.json").exists():
        shutil.copy(X.OUT / "adversarial_eta.json", out / "adversarial_eta.json")
    jobs = [(mk, prec, isl, X.U, s) for mk, prec, isl in R.WORKLOADS if mk == "llama31_70b" for s in X.SETTINGS]
    with ProcessPoolExecutor(workers, initializer=_init, initargs=(f, delta)) as ex:
        for r in ex.map(_case, jobs):
            b = r["best"] or {}
            print(f"f={f:g}", r["model"], r["isl"], r["setting"], r["ratio_4yr"] and round(r["ratio_4yr"], 3),
                  b.get("design"), b.get("mode"), b.get("S") and round(b["S"]), flush=True)


if __name__ == "__main__":
    run(float(sys.argv[1]), float(sys.argv[2]) * 1e-6 if len(sys.argv) > 2 else 0.25e-6)
