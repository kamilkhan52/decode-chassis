"""EXP50: real-traffic adjustment of the EXP44 seeds and the HGX B300 on Qwen3-235B at 20 / 50 / 75 tok/s per user (EXP45 arm C
windows, EXP49 goodput rule and extended tables, EXP47 like-for-like B300 table). Preregistered:
experiments/EXP50_traffic_factor_by_speed.md. Not under nice.
Run: python3 -B tools/exp50_speed_replay.py [u ...]     (default 50 20 75; reruns skip finished cells)
Output: results/EXP50/u<u>.json
"""
import json
import os
import sys
from pathlib import Path

os.environ.update(AISIM_MODEL="Qwen/Qwen3-235B-A22B-FP8", KV_BYTES="96256", GOODPUT_TTFT_MS="2000", GOODPUT_TTFT_PCT="p90",
                  EXP45_CRASH_AS_FAIL="1")
os.environ.pop("GPU_LAYOUT", None)
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import fidelity as F  # noqa: E402
from search import evaluator as E  # noqa: E402
import chassis_timing_table as CT  # noqa: E402
import exp47_b300_table as B  # noqa: E402

OUT = ROOT / "results" / "EXP50"
TR = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
      "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
FAMS = ("hbm4", "hbm3e", "gddr7_fanout")
_make = CT.make_table
ORIG = F._replay_module


def make_ext(design, model, prec, isl, osl, u, batch_cap=None):
    """EXP49 amendment A: batch rows up to the KV capacity at 1k context (clamp-free replay)."""
    t = _make(design, model, prec, isl, osl, u)
    return _make(design, model, prec, isl, osl, u, batch_cap=t["kv_capacity_tokens_per_replica"] / 1024)


CT.make_table = make_ext


def module(wd, u):
    os.environ["GOODPUT_TPOT_MS"] = str(1000 / u)
    rp = ORIG(wd)
    rp.TRACES.update(TR)
    assert abs(rp.TPOT_MS - 1000 / u) < 1e-9
    pb = rp.part_b

    def part_b(target, trace, concs, mean_lengths=False):     # crash / refusal as failure (EXP45-49 runners)
        try:
            return pb(target, trace, concs, mean_lengths)
        except RuntimeError as e:
            if "chassis_table" not in str(e) and "resource_limited" not in str(e):
                raise
            return [dict(run=f"crash_c{concs[0]}", concurrency=concs[0], median_tpot_ms=float("inf"),
                         p90_tpot_ms=float("inf"), output_tok_s=0.0, window_share=None, crashed=str(e)[:200])]
    rp.part_b = part_b
    return rp


def cell(rp, target, tr, mean, c0):
    g = rp.goodput(target, tr, mean, c0, include_runs=True)
    sel = g.get("selected") or {}
    return dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"], median_tpot_ms=g.get("median_tpot_ms"),
                p90_ttft_ms=sel.get("p90_ttft_ms"), window_share=sel.get("window_share"))


def factor(cells, tr):
    t, s = cells[f"{tr}|trace"], cells[f"{tr}|synthetic"]
    return (t["output_tok_s"] / s["output_tok_s"] if s["output_tok_s"] else None,
            all((c["window_share"] or 0) >= 0.5 for c in (t, s)))


def run_u(u):
    op = OUT / f"u{u}.json"
    res = json.loads(op.read_text()) if op.exists() else {}
    save = lambda: op.write_text(json.dumps(res, indent=1, default=float))  # noqa: E731
    base = OUT / f"u{u}"
    # 1. B300 in AISim (EXP45 arm C layout)
    g = res.setdefault("gpu_aisim", dict(cells={}))
    rp = module(base / "work_gpu", u)
    for tr in TR:
        for mean in (False, True):
            k = f"{tr}|{'synthetic' if mean else 'trace'}"
            if k not in g["cells"]:
                g["cells"][k] = cell(rp, "gpu", tr, mean, 256)
                save()
                print(u, "gpu", k, g["cells"][k], flush=True)
    # 2. B300 timed like the chassis (EXP47 variant B scale, operating point at u)
    P = B.fitted_params()
    s = json.loads((ROOT / "results/EXP47/b300_table.json").read_text())["scale_B"]
    B.U = float(u)
    t = B.table(P, s)
    gt = F.grouped_tables(t)
    wd = base / "work_b300_table"
    wd.mkdir(parents=True, exist_ok=True)
    p = wd / f"b300_u{u}.json"
    p.write_text(json.dumps(gt["tables"]["slowest"]))
    p.with_suffix(".provider.json").write_text(json.dumps(gt["tables"]["slowest"]["provider_config"]))
    tb = res.setdefault("gpu_table", dict(scale=s, op=t["model_operating_point"], cells={}))
    rp = module(wd, u)
    c0 = max(8, int(t["model_operating_point"]["batch_per_replica"]))
    for tr in TR:
        for mean in (False, True):
            k = f"{tr}|{'synthetic' if mean else 'trace'}"
            if k not in tb["cells"]:
                tb["cells"][k] = cell(rp, str(p), tr, mean, c0)
                save()
                print(u, "table", k, tb["cells"][k], flush=True)
    for d in (g, tb):
        for tr in TR:
            d[f"factor_{tr}"], d[f"qualified_{tr}"] = factor(d["cells"], tr)
    save()
    # 3. Chassis seeds at u
    F.SERVING = dict(model="qwen3_235b", prec="fp8", isl=8192, osl=1024, u=float(u), traces=tuple(TR))
    F._replay_module = lambda w: module(w, u)
    # serving_slowest's own adjustment needs a B300 factor; at 75 tok/s AISim's B300 has none, so the table's is passed there
    # (the applied numbers below are computed from the chassis factor directly, with the rule stated there).
    F.gpu_reference = lambda tr: dict(factor=g[f"factor_{tr}"] or tb[f"factor_{tr}"],
                                      trace_tok_s=g["cells"][f"{tr}|trace"]["output_tok_s"])
    sc = json.loads((ROOT / "results/PHASE7/speed_context.json").read_text())
    for fam in FAMS:
        if fam in res.get("families", {}) and "error" not in res["families"][fam]:
            continue
        d = E.validate(json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["design"])
        try:
            r = F.serving_slowest(d, base / f"work_{fam}", modes=("slowest",))
        except (Exception, SystemExit) as e:  # noqa: BLE001
            res.setdefault("families", {})[fam] = dict(error=f"{type(e).__name__}: {e}"[:300])
            save()
            continue
        row = dict(layout=r["layout"], cells=r["cells"])
        for tr in TR:
            a = r["adjustments"][f"slowest|{tr}"]
            st = sc[fam]["qwen3"][f"{tr}|u{u}"]["steady"]
            held = sc[fam]["qwen3"][f"{tr}|u{u}"]["traffic"]
            cf = a["chassis_factor"]
            # Deviation (00:58): at 75 tok/s AISim's B300 has no goodput (its step floor is above 13.3 ms), so its factor is
            # None; the B300 factor then comes from the like-for-like table alone (qualification from the table cells).
            ai = st * cf / g[f"factor_{tr}"] if (cf and g[f"factor_{tr}"]) else None
            tt = st * cf / tb[f"factor_{tr}"] if (cf and tb[f"factor_{tr}"]) else None
            if ai is None:
                q = a["qualified"] and tb[f"qualified_{tr}"]
                app = tt
            else:
                q = a["qualified"] and g[f"qualified_{tr}"]
                app = min(ai, tt) if (tb[f"qualified_{tr}"] and tt) else ai
            row[tr] = dict(steady=st, chassis_factor=cf, qualified=q, with_aisim_b300=ai, with_table_b300=tt,
                           applied=app, held_at_35=held)
        res.setdefault("families", {})[fam] = row
        save()
        print(u, fam, {tr: (round(row[tr]["applied"] or 0, 3), round(row[tr]["held_at_35"] or 0, 3), row[tr]["qualified"])
                       for tr in TR}, flush=True)
    F._replay_module = ORIG


def table_ext(u):
    """Amendment A: B300 table with batch rows to its KV capacity at 1k context; all four cells at speed u; re-applies."""
    op = OUT / f"u{u}.json"
    res = json.loads(op.read_text())
    save = lambda: op.write_text(json.dumps(res, indent=1, default=float))  # noqa: E731
    P = B.fitted_params()
    s = json.loads((ROOT / "results/EXP47/b300_table.json").read_text())["scale_B"]
    B.U = float(u)
    old = B.table(P, s)
    cap = old["kv_capacity_tokens_per_replica"] / 1024
    t = json.loads(json.dumps(old))
    pc = t["provider_config"]
    batches = sorted(set(pc["batch"]) | {float(x) for x in (3072, 4096, 6144, 8192) if x <= cap} | {float(round(cap))})
    pc.update(batch=batches, decode_ms=[[B.step_ms(b, c, P, s) for c in pc["context"]] for b in batches])
    for i, b in enumerate(old["provider_config"]["batch"]):           # rows inside the old grid unchanged
        assert pc["decode_ms"][batches.index(b)] == old["provider_config"]["decode_ms"][i]
    gt = F.grouped_tables(t)
    wd = OUT / f"u{u}" / "work_b300_table_ext"
    wd.mkdir(parents=True, exist_ok=True)
    p = wd / f"b300_u{u}_ext.json"
    p.write_text(json.dumps(gt["tables"]["slowest"]))
    p.with_suffix(".provider.json").write_text(json.dumps(gt["tables"]["slowest"]["provider_config"]))
    tb = res.setdefault("gpu_table_ext", dict(scale=s, batch_cap=cap, grid_top=batches[-1], cells={}))
    rp = module(wd, u)
    c0 = max(8, int(t["model_operating_point"]["batch_per_replica"]))
    for tr in TR:
        for mean in (False, True):
            k = f"{tr}|{'synthetic' if mean else 'trace'}"
            if k not in tb["cells"]:
                tb["cells"][k] = cell(rp, str(p), tr, mean, c0)
                save()
                print(u, "table_ext", k, tb["cells"][k], flush=True)
    for tr in TR:
        tb[f"factor_{tr}"], tb[f"qualified_{tr}"] = factor(tb["cells"], tr)
    g = res["gpu_aisim"]
    for fam, row in res.get("families", {}).items():
        for tr in TR:
            r = row.get(tr)
            if not r or not r.get("chassis_factor"):
                continue
            tt = r["steady"] * r["chassis_factor"] / tb[f"factor_{tr}"] if tb[f"factor_{tr}"] else None
            r.update(with_table_b300_old_grid=r["with_table_b300"], with_table_b300=tt,
                     applied=(min(x for x in (r["with_aisim_b300"], tt) if x) if (tb[f"qualified_{tr}"] and tt)
                              else r["with_aisim_b300"]))
        print(u, fam, {tr: (round(row[tr]["applied"] or 0, 3), row[tr]["qualified"]) for tr in TR if tr in row}, flush=True)
    res["table_used"] = "gpu_table_ext"
    save()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:2] == ["--table-ext"]:
        for u in [int(x) for x in sys.argv[2:]]:
            table_ext(u)
        return
    for u in [int(x) for x in sys.argv[1:]] or [50, 20, 75]:
        run_u(u)


if __name__ == "__main__":
    main()
