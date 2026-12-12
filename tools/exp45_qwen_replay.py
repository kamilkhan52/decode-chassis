"""EXP45: replay the HBM designs (EXP44 seeds, evaluator v5.7) on Qwen3-235B-A22B FP8 real traffic (Mooncake chat and tool)
with the R1 hook's check (search.fidelity.serving_slowest), against EXP17's archived B300 Qwen3 rows.
Preregistered: experiments/EXP45_qwen3_hbm_replay.md. Not under nice (AISim calls os.nice itself).
The fidelity cache is keyed by design, not model, so this calls serving_slowest directly with its own work folder.
Output: results/EXP45/<family>.json (rerun skips finished families).
Run: python3 -B tools/exp45_qwen_replay.py [--armB] [family ...]
Arm B (amendment A, registered 04:31): EXP20's 8,000-request Bailian windows, B300 traffic factors from
results/EXP20/bailian_extended/analysis.json; output results/EXP45/armB_<family>.json, work folders work_B_<family>.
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


EXT = ROOT / "results/EXP20/bailian_extended"


def arm_b():
    """Switch the replay to the 8k Bailian windows and their archived B300 factors (amendment A)."""
    gpu = json.loads((EXT / "analysis.json").read_text())["traces"]
    traces = {"bltraceA": EXT / "traces/traceA_0_8000.jsonl", "blcoder": EXT / "traces/coder_0_8000.jsonl"}
    F.SERVING["traces"] = tuple(traces)
    orig = F._replay_module

    def replay_module(workdir):
        rp = orig(workdir)
        rp.TRACES.update(traces)
        if os.environ.get("EXP45_CRASH_AS_FAIL"):
            # Deviation (04:36, after HBM4 arm B crashed twice): AISim's grouped chassis_table fails when concurrency
            # exceeds the table's batch grid (<= 1.3 x the model's max batch); count such a point as a TPOT failure so the
            # goodput bracket stops below it. Only used in this runner; tools/exp13_replay.py is unchanged.
            pb = rp.part_b

            def part_b(target, trace, concs, mean_lengths=False):
                try:
                    return pb(target, trace, concs, mean_lengths)
                except RuntimeError as e:
                    if "chassis_table" not in str(e):
                        raise
                    return [dict(run=f"crash_c{concs[0]}", concurrency=concs[0], median_tpot_ms=float("inf"),
                                 p90_tpot_ms=float("inf"), output_tok_s=0.0, window_share=None, crashed=str(e)[:200])]
            rp.part_b = part_b
        return rp
    F._replay_module = replay_module
    F.gpu_reference = lambda tr: dict(factor=gpu[tr]["gpu_factor"], trace_tok_s=gpu[tr]["gpu_trace_tok_s"])


EXT_C = ROOT / "results/EXP45/armC_traces"
N_C = 24000
CLEAN = Path.home() / "vidur-rl-explain/vidur-rl/data/cleantrace"
CONVERTER = Path.home() / "vidur-rl-aisim/tools/window_to_mooncake.py"


def armc_traces() -> dict:
    """Amendment B: the first 24,000 rows of each Bailian CSV, converted as EXP20 did, prefix-checked against the 8k windows."""
    import itertools
    import subprocess
    import tempfile
    EXT_C.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, stem in (("bltraceA", "traceA"), ("blcoder", "coder")):
        path = EXT_C / f"{stem}_0_{N_C}.jsonl"
        if not path.exists():
            with tempfile.TemporaryDirectory() as tmp:
                csv = Path(tmp) / "window.csv"
                with (CLEAN / f"bailian_{stem}.csv").open() as src, csv.open("w") as w:
                    w.writelines(itertools.islice(src, N_C + 1))
                conv = Path(tmp) / path.name
                subprocess.run([sys.executable, str(CONVERTER), str(csv), str(conv), "1"], check=True)
                conv.replace(path)
        lines = path.read_bytes().splitlines(keepends=True)
        assert len(lines) == N_C, (path, len(lines))
        assert b"".join(lines[:8000]) == (EXT / f"traces/{stem}_0_8000.jsonl").read_bytes(), path
        out[name] = path
    return out


def armc_gpu(traces: dict) -> dict:
    """B300 rows on the 24k windows (EXP17 settings, DEP8): real and mean-length goodput, start 256 as EXP20."""
    gp = OUT / "armC_gpu.json"
    res = json.loads(gp.read_text()) if gp.exists() else {}
    if all(t in res for t in traces):
        return res
    rp = F._replay_module(OUT / "work_C_gpu")
    rp.TRACES.update(traces)
    os.environ.pop("GPU_LAYOUT", None)
    for tr in traces:
        if tr in res:
            continue
        cells = {}
        for mean in (False, True):
            g = rp.goodput("gpu", tr, mean, 256, include_runs=True)
            sel = g.get("selected") or {}
            cells["synthetic" if mean else "trace"] = dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"],
                                                          median_tpot_ms=g.get("median_tpot_ms"), window_share=sel.get("window_share"))
        t, m = cells["trace"], cells["synthetic"]
        res[tr] = dict(cells=cells, gpu_factor=t["output_tok_s"] / m["output_tok_s"], gpu_trace_tok_s=t["output_tok_s"],
                       gpu_qualified=all((c["window_share"] or 0) >= 0.5 for c in cells.values()))
        gp.write_text(json.dumps(res, indent=1))
        print("gpu", tr, res[tr], flush=True)
    return res


def arm_c():
    """Amendment B (23:20): 24k Bailian windows, B300 factors from our own rerun on them, crash-as-failure for all families."""
    traces = armc_traces()
    gpu = armc_gpu(traces)
    os.environ["EXP45_CRASH_AS_FAIL"] = "1"
    os.environ["EXP45_MODES"] = "slowest"
    arm_b()                                   # installs the crash-as-failure wrapper and the 8k traces ...
    orig = F._replay_module

    def replay_module(workdir):
        rp = orig(workdir)
        rp.TRACES.update(traces)             # ... which this replaces with the 24k windows (same names)
        return rp
    F._replay_module = replay_module
    F.SERVING["traces"] = tuple(traces)
    F.gpu_reference = lambda tr: dict(factor=gpu[tr]["gpu_factor"], trace_tok_s=gpu[tr]["gpu_trace_tok_s"])


def main():
    args = sys.argv[1:]
    arm = "C" if "--armC" in args else "B" if "--armB" in args else "A"
    if arm == "B":
        arm_b()
    elif arm == "C":
        arm_c()
    prefix = {"A": "", "B": "armB_", "C": "armC_"}[arm]
    fams = [a for a in args if not a.startswith("--")] or FAMILIES
    designs = json.loads((ROOT / "results/PHASE7/rack_carryover.json").read_text())["designs"]
    OUT.mkdir(parents=True, exist_ok=True)
    for fam in fams:
        p = OUT / f"{prefix}{fam}.json"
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
        row = dict(family=fam, arm=arm, design=d, steady_qwen3_serving_off=steady_off, steady_qwen3_serving_on=steady_on,
                   pp=ev["pp"] if ev else None)
        if not ev or ev["pp"] != 1:
            row["error"] = "steady layout pipelines over several stages or is infeasible; AISim tables are single-stage"
        else:
            try:
                modes = tuple(os.environ.get("EXP45_MODES", "balanced,slowest").split(","))   # slowest alone decides the rule
                row["modes"] = modes
                wd = "" if arm == "A" else f"{arm}_"      # 23:20 fix: `b` was reused for the built design (arm A mislabel risk)
                r = F.serving_slowest(d, OUT / f"work_{wd}{fam}{'_' + modes[0] if len(modes) == 1 else ''}", modes=modes)
                row.update(replay=r, factor=r["factor"],
                           corrected_qwen3=round(steady_off * r["factor"], 4) if r["factor"] else None)
            except (Exception, SystemExit) as e:  # noqa: BLE001
                row["error"] = f"{type(e).__name__}: {e}"[:400]
        row["seconds"] = round(time.time() - t0, 1)
        p.write_text(json.dumps(row, indent=1, default=float))
        print(fam, row.get("corrected_qwen3"), row.get("factor"), row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
