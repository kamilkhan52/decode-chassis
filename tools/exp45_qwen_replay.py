"""EXP45: replay the HBM designs (EXP44 seeds, evaluator v5.7) on Qwen3-235B-A22B FP8 real traffic (Mooncake chat and tool)
with the R1 hook's check (search.fidelity.serving_slowest), against EXP17's archived B300 Qwen3 rows.
Preregistered: experiments/EXP45_qwen3_hbm_replay.md. Not under nice (AISim calls os.nice itself).
The fidelity cache is keyed by design, not model, so this calls serving_slowest directly with its own work folder.
Output: results/EXP45/<family>.json (rerun skips finished families).
Run: python3 -B tools/exp45_qwen_replay.py [family ...]
"""
import json
import os
import sys
import time
from pathlib import Path

os.environ.update(AISIM_MODEL="Qwen/Qwen3-235B-A22B-FP8", KV_BYTES="96256")   # EXP17/EXP20 settings
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results" / "EXP45"
F.SERVING = dict(model="qwen3_235b", prec="fp8", isl=8192, osl=1024, u=35.0, traces=("conv", "tool"))
F.GPU_ARCHIVE = ROOT / "results" / "EXP17" / "goodput.jsonl"
FAMILIES = ("hbm4", "hbm3e", "gddr7_fanout")


def main():
    fams = sys.argv[1:] or FAMILIES
    designs = json.loads((ROOT / "results/PHASE7/rack_carryover.json").read_text())["designs"]
    OUT.mkdir(parents=True, exist_ok=True)
    for fam in fams:
        p = OUT / f"{fam}.json"
        if p.exists():
            continue
        d = E.validate(designs[fam]["design"])
        t0 = time.time()
        E.SERVING_TERM = False                       # as the R1 hook: steady ratio without the serving term
        steady_off = E.score(d)["ratio_qwen3_235b_35"]
        E.SERVING_TERM = True
        steady_on = E.score(d)["ratio_qwen3_235b_35"]
        import model.chassis as C
        b, I = E.build_design(d, "mid")
        _, tau, cf, em = E.SETTING
        P = C.chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
        S = F.SERVING
        ev = C.evaluate(b, S["model"], S["prec"], S["isl"], S["osl"], 1 / S["u"], P, drafts=(0,))
        row = dict(family=fam, design=d, steady_qwen3_serving_off=steady_off, steady_qwen3_serving_on=steady_on,
                   pp=ev["pp"] if ev else None)
        if not ev or ev["pp"] != 1:
            row["error"] = "steady layout pipelines over several stages or is infeasible; AISim tables are single-stage"
        else:
            try:
                r = F.serving_slowest(d, OUT / f"work_{fam}")
                row.update(replay=r, factor=r["factor"],
                           corrected_qwen3=round(steady_off * r["factor"], 4) if r["factor"] else None)
            except (Exception, SystemExit) as e:  # noqa: BLE001
                row["error"] = f"{type(e).__name__}: {e}"[:400]
        row["seconds"] = round(time.time() - t0, 1)
        p.write_text(json.dumps(row, indent=1, default=float))
        print(fam, row.get("corrected_qwen3"), row.get("factor"), row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
