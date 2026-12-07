"""G4 multi-fidelity hook (EXP31): run admitted simulator checks on a few top designs, cached by design hash.

The analytic evaluator (search/evaluator.py) still screens every candidate. This module takes a handful of designs
(each search generation's top ~5, or named seeds), runs the G3 simulator checks on them, and turns the checks whose
tool passed its anchor ("admitted") into a logged correction factor on the evaluator score. Checks whose tool failed or
was never anchored run only as diagnostics and never change a score.

Cache: results/fidelity/cache/<hash>/<check>.json, hash = sha256 of the canonical validated design, the evaluator
version and the check version. A rerun with a finished cache entry starts no simulator.

Usage from code:  r = run_check("serving_slowest", design);  c = correction({name: r})
CLI wrapper:      tools/fidelity_run.py
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE = ROOT / "results" / "fidelity" / "cache"
LOG = ROOT / "results" / "fidelity" / "log.jsonl"


def evaluator_version() -> str:
    """Rule set of search/device.py (v5.1 for EXP31's cache, v5.3 from EXP33); part of every design hash."""
    from search import device, evaluator
    return device.RULESET + ("+serving34" if evaluator.SERVING_TERM else "")

# Admission registry (G3 outcomes). Only "admitted" checks may change a score.
ADMISSION = {
    "serving_slowest": dict(tool="AISim (chassis_table provider, grouped attention)", status="admitted",
                            scope="relative serving adjustment versus B300 on the same traces",
                            basis="EXP13/15/17/20 integration; B300 side is AISim's own path", version=1),
    "chiplet_cost": dict(tool="Chiplet Actuary 42dd5de", status="admitted",
                         scope="relative split-versus-monolithic recurring die cost only", basis="EXP27", version=0),
    "ddr5_stream": dict(tool="Ramulator 2.0", status="diagnostic",
                        scope="DDR5 read-only streams (mixed traffic missed the 15% gate)", basis="EXP24", version=0),
    "die_area": dict(tool="CACTI 7", status="not_admitted", scope="-", basis="EXP25 (+46%/+64%)", version=0),
    "compute_area": dict(tool="LLMCompass", status="not_admitted", scope="-", basis="EXP26 (B300 -33%)", version=0),
}

# serving_slowest: workload and traffic (EXP13 primary traces; B300 denominators archived there).
SERVING = dict(model="deepseek_v3", prec="fp4", isl=8192, osl=1024, u=35.0, traces=("conv", "tool"))
GPU_ARCHIVE = ROOT / "results" / "EXP13" / "goodput.jsonl"
WINDOW_MIN = 0.5            # EXP20: a selected cell qualifies with >= half its simulated time in the steady window


def canonical(design: dict) -> str:
    return json.dumps(design, sort_keys=True, separators=(",", ":"), default=float)


def design_hash(design: dict, check: str) -> str:
    v = ADMISSION[check]["version"]
    return hashlib.sha256(f"{evaluator_version()}|{check}|{v}|{canonical(design)}".encode()).hexdigest()[:16]


def _validated(design: dict) -> dict:
    sys.path.insert(0, str(ROOT))
    from search import evaluator as E
    return E.validate(design)


def cache_path(design: dict, check: str) -> pathlib.Path:
    return CACHE / design_hash(_validated(design), check) / f"{check}.json"


def run_check(check: str, design: dict, **kw) -> dict:
    """Run one check on one design, or return the cached result."""
    if check not in CHECKS:
        raise KeyError(f"no implementation for check {check!r}; registered: {sorted(CHECKS)}")
    v = _validated(design)
    h = design_hash(v, check)
    p = CACHE / h / f"{check}.json"
    if p.exists() and p.stat().st_size > 0:
        r = json.loads(p.read_text())
        r["cached"] = True
        return r
    t0 = time.time()
    r = CHECKS[check](v, CACHE / h, **kw)
    r.update(check=check, hash=h, design=v, admission=ADMISSION[check], seconds=round(time.time() - t0, 1))
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(r, indent=1, default=float))
    tmp.replace(p)
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps(dict(t=time.strftime("%Y-%m-%d %H:%M:%S"), check=check, hash=h,
                                factor=r.get("factor"), qualified=r.get("qualified"))) + "\n")
    r["cached"] = False
    return r


def correction(results: dict) -> dict:
    """Combine check results into one multiplicative score correction. Only admitted checks with a factor count."""
    f, used, diag = 1.0, [], []
    for name, r in results.items():
        if ADMISSION[name]["status"] == "admitted" and r.get("factor") is not None:
            f *= r["factor"]
            used.append(name)
        else:
            diag.append(name)
    return dict(factor=f, applied=used, diagnostic=diag)


# ---------------------------------------------------------------- serving_slowest (AISim, EXP20 grouped attention)

def grouped_tables(table: dict) -> dict:
    """EXP20 construction: per-KV-token coefficient from the table's context slope, checked linear on the whole grid."""
    src = table["provider_config"]
    groups, rem = divmod(table["replica_width_chips"], table["attn_tp"])
    if rem or groups < 2 or not table["dpattn"]:
        raise ValueError("grouped attention needs attention data parallelism with >= 2 groups")
    ctx = src["context"]
    lo, hi = ctx[0], ctx[-1]
    slope = (src["decode_ms"][-1][-1] - src["decode_ms"][-1][0]) / (hi - lo) / src["batch"][-1]
    for b, row in zip(src["batch"], src["decode_ms"]):
        for c, t in zip(ctx, row):
            if not math.isclose(t, row[0] + slope * b * (c - lo), rel_tol=1e-9, abs_tol=1e-9):
                raise ValueError(f"table not linear in context at batch {b}, context {c}")
    out = {}
    for mode in ("balanced", "slowest"):
        prov = {**src, "grouped_attention": dict(groups=groups, ms_per_kv_token=slope * groups,
                                                 charge_skew=mode == "slowest")}
        out[mode] = {**table, "provider_config": prov}
    return dict(groups=groups, ms_per_kv_token=slope * groups, tables=out)


def gpu_reference(trace: str) -> dict:
    rows = [json.loads(x) for x in GPU_ARCHIVE.read_text().splitlines() if x.strip()]
    g = {r["mean"]: r for r in rows if r["target"] == "gpu" and r["trace"] == trace}
    return dict(trace_tok_s=g[False]["output_tok_s"], synthetic_tok_s=g[True]["output_tok_s"],
                trace_conc=g[False]["concurrency"], synthetic_conc=g[True]["concurrency"],
                factor=g[False]["output_tok_s"] / g[True]["output_tok_s"])


def _replay_module(workdir: pathlib.Path):
    """tools/exp13_replay.py with its run directory moved into this design's cache folder."""
    os.environ["EXP_DIR"] = str(workdir.relative_to(ROOT / "results"))
    sys.path.insert(0, str(ROOT / "tools"))
    import importlib
    import exp13_replay as rp
    rp = importlib.reload(rp)               # EXP_DIR / RUNS are read at import
    return rp


def _window_share(rp, row) -> float | None:
    run = rp.RUNS / f"{row['run']}.json"
    if not run.exists():
        return None
    return json.loads(run.read_text()).get("window", {}).get("window_share")


def serving_slowest(design: dict, workdir: pathlib.Path, modes=("balanced", "slowest"), traces=None) -> dict:
    sys.path.insert(0, str(ROOT / "tools"))
    from chassis_timing_table import make_table
    S = SERVING
    traces = tuple(traces or S["traces"])
    table = make_table(design, S["model"], S["prec"], S["isl"], S["osl"], S["u"])
    a = table["attn_tp"]
    if table["dpattn"] and a and table["replica_width_chips"] // a >= 2:
        g = grouped_tables(table)
    else:
        # Tensor-parallel attention or one group: nothing to wait for, so both modes replay the plain table
        # (as tools/exp31_layouts.py does for such layouts; EXP36, 2026-12-06).
        g = dict(groups=1, ms_per_kv_token=None, tables={m: table for m in ("balanced", "slowest")})
    workdir.mkdir(parents=True, exist_ok=True)
    rp = _replay_module(workdir)
    paths = {}
    for mode in modes:
        p = workdir / f"t_{mode}.json"
        p.write_text(json.dumps(g["tables"][mode]))
        p.with_suffix(".provider.json").write_text(json.dumps(g["tables"][mode]["provider_config"]))
        paths[mode] = p
    op = table["model_operating_point"]
    c0 = max(8, int(op["batch_per_replica"] * table["replicas"]))
    cells = {}
    for mode in modes:
        for tr in traces:
            for mean in (False, True):
                key = f"{mode}|{tr}|{'synthetic' if mean else 'trace'}"
                res = rp.goodput(str(paths[mode]), tr, mean, c0, include_runs=True)
                sel = res.get("selected") or {}
                cells[key] = dict(concurrency=res["concurrency"], output_tok_s=res["output_tok_s"],
                                  median_tpot_ms=res.get("median_tpot_ms"), p90_tpot_ms=res.get("p90_tpot_ms"),
                                  window_share=sel.get("window_share"), n_runs=len(res.get("runs", {})),
                                  first_fail=min((c for c, r in res.get("runs", {}).items()
                                                  if r["median_tpot_ms"] > rp.TPOT_MS), default=None))
    adj = {}
    for mode in modes:
        for tr in traces:
            t, s = cells[f"{mode}|{tr}|trace"], cells[f"{mode}|{tr}|synthetic"]
            gpu = gpu_reference(tr)
            chassis_factor = t["output_tok_s"] / s["output_tok_s"] if s["output_tok_s"] else None
            q = all((c["window_share"] or 0) >= WINDOW_MIN for c in (t, s))
            adj[f"{mode}|{tr}"] = dict(chassis_factor=chassis_factor, gpu_factor=gpu["factor"],
                                       adjustment=(chassis_factor / gpu["factor"]) if chassis_factor else None,
                                       qualified=q, steady_model_tok_s=op["tok_s_chassis"])
    slow_q = [a["adjustment"] for k, a in adj.items() if k.startswith("slowest|") and a["qualified"]
              and a["adjustment"]]
    factor = math.exp(sum(math.log(x) for x in slow_q) / len(slow_q)) if slow_q else None
    return dict(workload=S, groups=g["groups"], ms_per_kv_token=g["ms_per_kv_token"],
                layout=dict(replicas=table["replicas"], width=table["replica_width_chips"], ep=table["ep"],
                            attn_tp=table["attn_tp"], batch_per_replica=op["batch_per_replica"],
                            seqs_per_group=op["batch_per_replica"] / g["groups"]),
                table_decode_ms=table["provider_config"]["decode_ms"], cells=cells, adjustments=adj,
                factor=factor, qualified=len(slow_q), n_primary=len(traces))


CHECKS = {"serving_slowest": serving_slowest}
