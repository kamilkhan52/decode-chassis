"""Compare EXP16 H100 NVL timings to the frozen Hopper model and audit the implied bandwidth.

Run from the repository with python3 -B tools/exp16_analyze.py. Raw timings and the resulting
analysis.json live under results/EXP16. Each timing protocol has its own cohort.
"""
from __future__ import annotations

import json
import pathlib
import statistics
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model.arch import kv_bytes_per_token, load_workloads  # noqa: E402
from model.decode_step import distinct_experts  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402
from model.gpu_step import HW, step_time  # noqa: E402

KEY = {"Qwen/Qwen3-8B-FP8": "qwen3_8b", "Qwen/Qwen3-30B-A3B-FP8": "qwen3_30b_a3b"}
WORKLOADS = load_workloads()["models"]
RESULTS = ROOT / "results" / "EXP16"
FILES = {
    "original": ("decode.jsonl",),
    "graph_no_min_tokens": ("moe_graph_no_min_tokens.jsonl", "dense_graph_no_min_tokens.jsonl"),
    "eager_no_min_tokens": ("moe_eager_no_min_tokens.jsonl",),
}
GRID = {(1024, b) for b in (1, 4, 16, 64, 256)} | {(8192, b) for b in (1, 4, 16, 48)}
MAX_MEDIAN_ERROR = 0.15
LOW_SHARE = 0.55
REFERENCE_SHARE = 0.62
WIDTH_EXPONENT = 0.8


def weight_bytes(mkey: str, checkpoint: dict, batch: int) -> float:
    m = WORKLOADS[mkey]
    other = checkpoint["other"]
    # The engine loads unquantized FP32 tensors into BF16 model parameters.
    # Expert FP32 tensors are quantization scales and stay FP32.
    weights = sum(other.values()) - other.get("F32", 0) / 2
    if m["type"] == "moe":
        touched = distinct_experts(m["routed_experts"], m["active_experts"], batch)
        weights += sum(checkpoint["routed_experts"].values()) * touched / m["routed_experts"]
    return weights


def analyse(raw: list[dict], checkpoints: dict, copy_bw: float, calibration) -> list[dict]:
    hw_bw = HW["h100nvl"]["bw"]
    out = []
    used = set()
    for record in raw:
        if record["kind"] != "decode":
            continue
        mk = KEY[record["model"]]
        ctx, batch = record["ctx"], record["batch"]
        point = mk, ctx, batch
        if point in used or (ctx, batch) not in GRID:
            raise ValueError(f"Unexpected or duplicate cell {point}")
        used.add(point)
        m = WORKLOADS[mk]
        measured = record["step_s"]
        mean_ctx = record["mean_ctx"]
        pred = step_time("h100nvl", mk, "fp8", 1, 1, False, batch, mean_ctx, calibration)
        weights = weight_bytes(mk, checkpoints[record["model"]]["tensors"], batch)
        kv = kv_bytes_per_token(m, 1.0) * mean_ctx * batch
        payload = weights + kv
        row = dict(
            model=mk, ctx=ctx, batch=batch, measured_ms=measured * 1e3,
            predicted_ms=pred.t_step * 1e3, err=pred.t_step / measured - 1,
            spread=record["spread"], bytes_gb=payload / 1e9, kv_gb=kv / 1e9,
            bw_share_spec=payload / measured / hw_bw, bw_share_copy=payload / measured / copy_bw,
            predicted_fixed_ms=pred.t_fixed * 1e3,
            unexplained_ms=(measured - pred.t_step) * 1e3,
        )
        if batch == 1:
            residual = (measured - payload / copy_bw) / m["layers"] * 1e6
            row.update(copy_residual_per_layer_us=residual,
                       copy_residual_per_layer_deepseek_us=residual * (7168 / m["hidden"]) ** WIDTH_EXPONENT)
        out.append(row)
    return out


def summarise(rows: list[dict]) -> dict:
    err = statistics.median(abs(r["err"]) for r in rows)
    points = {(r["ctx"], r["batch"]): r for r in rows}
    small = [r["bw_share_spec"] for r in rows if r["batch"] <= 16]
    deltas = []
    for batch in sorted({b for _, b in points}):
        if (1024, batch) in points and (8192, batch) in points:
            short, long = points[1024, batch], points[8192, batch]
            dt = long["measured_ms"] - short["measured_ms"]
            deltas.append(dict(
                batch=batch, measured_delta_ms=dt,
                predicted_delta_ms=long["predicted_ms"] - short["predicted_ms"],
                implied_marginal_kv_tb_s=(long["kv_gb"] - short["kv_gb"]) / dt if dt > 0 else None,
            ))
    complete = points.keys() == GRID
    return dict(
        n=len(rows), complete=complete, median_abs_err=err,
        model_check_pass=(err <= MAX_MEDIAN_ERROR if complete else None),
        bw_share_spec=[min(r["bw_share_spec"] for r in rows), max(r["bw_share_spec"] for r in rows)],
        bw_share_spec_b1_16=[min(small), max(small)] if small else None,
        flagged_spread=[(r["ctx"], r["batch"]) for r in rows if r["spread"] > 0.05],
        context_deltas=deltas,
    )


def compare_sampler(cohorts: dict) -> dict:
    original = {(r["model"], r["ctx"], r["batch"]): r["measured_ms"]
                for r in cohorts["original"]["rows"]}
    changes = defaultdict(list)
    for row in cohorts.get("graph_no_min_tokens", {}).get("rows", []):
        mk = row["model"]
        previous = original.get((mk, row["ctx"], row["batch"]))
        if previous is not None:
            changes[mk].append(row["measured_ms"] / previous - 1)
    return {mk: dict(n=len(values), min=min(values), max=max(values), median=statistics.median(values))
            for mk, values in changes.items()}


def main():
    checkpoints = json.loads((RESULTS / "checkpoint_breakdown.json").read_text())
    calibration = fitted_params()
    cohorts = {}
    for protocol, names in FILES.items():
        rows = defaultdict(list)
        copies = {}
        sources = []
        for name in names:
            path = RESULTS / name
            if not path.exists():
                continue
            raw = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
            copy = statistics.median(r["copy_bytes_per_s"] for r in raw if r["kind"] == "copy")
            sources.append(name)
            for row in analyse(raw, checkpoints, copy, calibration):
                rows[row["model"]].append(row)
                copies[row["model"]] = copy / 1e12
        if rows:
            cohorts[protocol] = dict(
                sources=sources, rows=[row for group in rows.values() for row in group],
                summaries={mk: dict(copy_tb_s=copies[mk], **summarise(group)) for mk, group in rows.items()},
            )
            print(json.dumps({protocol: cohorts[protocol]["summaries"]}, indent=1))

    output = dict(
        max_median_error=MAX_MEDIAN_ERROR, low_share=LOW_SHARE, reference_share=REFERENCE_SHARE,
        width_exponent=WIDTH_EXPONENT, fitted_eta_mem=calibration.eta_mem, cohorts=cohorts,
        paired_sampler_change=compare_sampler(cohorts),
    )
    repeat = RESULTS / "moe_repeatability.jsonl"
    if repeat.exists():
        raw = [json.loads(line) for line in repeat.read_text().splitlines() if line.strip()]
        copy = next(r["copy_bytes_per_s"] for r in raw if r["kind"] == "copy")
        row, = analyse(raw, checkpoints, copy, calibration)
        mk, ctx, batch = row["model"], row["ctx"], row["batch"]
        previous = {(r["ctx"], r["batch"]): r for r in cohorts["graph_no_min_tokens"]["rows"] if r["model"] == mk}
        previous[ctx, batch] = row
        output["repeatability"] = dict(row=row, with_replacement=summarise(list(previous.values())))
    (RESULTS / "analysis.json").write_text(json.dumps(output, indent=1) + "\n")


if __name__ == "__main__":
    main()
