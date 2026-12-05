#!/usr/bin/env python3
"""Run and analyze the frozen Qwen3 paired serving experiment from the repo root."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import itertools
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile

os.environ.update(EXP_DIR="EXP20", AISIM_MODEL="Qwen/Qwen3-235B-A22B-FP8", KV_BYTES="96256")
import exp13_replay as replay

ARCHIVE = Path("results/EXP17")
OUT = Path("results/EXP20")
DESIGNS = ("gddr7_qwen3", "custom_qwen3")
MODES = ("balanced", "slowest")
BAILIAN = Path.home() / "vidur-rl-explain/vidur-rl/data/cleantrace"
CONVERTER = Path.home() / "vidur-rl-aisim/tools/window_to_mooncake.py"


@dataclass(frozen=True)
class Trace:
    max_context: int
    requests: int
    sha256: str


def trace_inputs() -> dict[str, Trace]:
    traces = {}
    for name, path in replay.TRACES.items():
        raw = path.read_bytes()
        rows = [json.loads(line) for line in raw.splitlines()]
        traces[name] = Trace(
            max(r["input_length"] + r["output_length"] for r in rows),
            len(rows),
            hashlib.sha256(raw).hexdigest(),
        )
    return traces


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    temp.replace(path)


def archive_rows(directory: Path) -> dict:
    rows = [json.loads(line) for line in (directory / "goodput.jsonl").read_text().splitlines()]
    return {(Path(r["target"]).stem, r["trace"], r["mean"]): r for r in rows}


def serving_factor(rows, target: str, trace: str) -> float:
    return rows[target, trace, False]["output_tok_s"] / rows[target, trace, True]["output_tok_s"]


def make_tables() -> dict:
    """Recover the Qwen attention coefficient from each unmodified linear context axis."""
    tables = {}
    for name in DESIGNS:
        table = json.loads((ARCHIVE / "tables" / f"{name}.json").read_text())
        assert table["workload"]["model"] == "qwen3_235b" and table["workload"]["prec"] == "fp8"
        assert table["replicas"] == 1 and table["dpattn"] and table["kv_bytes_per_token"] == replay.KV_BYTES
        groups, remainder = divmod(table["replica_width_chips"], table["attn_tp"])
        assert not remainder and groups > 1
        source = table["provider_config"]
        contexts = source["context"]
        lo, hi = contexts[0], contexts[-1]
        assert len(source["batch"]) == len(source["decode_ms"])
        slopes = [(row[-1] - row[0]) / (hi - lo) / batch
                  for batch, row in zip(source["batch"], source["decode_ms"])]
        slope = slopes[-1]
        assert slope > 0
        for batch, row in zip(source["batch"], source["decode_ms"]):
            assert len(row) == len(contexts)
            for context, time in zip(contexts, row):
                expected = row[0] + slope * batch * (context - lo)
                assert math.isclose(time, expected, rel_tol=1e-10, abs_tol=1e-10), name
        tables[name] = dict(groups=groups, ms_per_kv_token=slope * groups, chassis=table["chassis"],
                            steady_tok_s=table["model_operating_point"]["tok_s_chassis"],
                            max_batch=source["batch"][-1], max_context=hi,
                            frozen_capacity_tokens=table["kv_capacity_tokens_per_replica"],
                            rank_capacity_tokens=table["kv_capacity_tokens_per_replica"] // (groups * 64) * 64)
        for mode in MODES:
            provider = {**source, "grouped_attention": dict(groups=groups, ms_per_kv_token=slope * groups,
                                                           charge_skew=mode == "slowest")}
            path = OUT / "tables" / f"{name}_{mode}.json"
            write_json(path, {**table, "provider_config": provider})
            write_json(path.with_suffix(".provider.json"), provider)
    return tables


def reproduce_gpu(archives: dict, traces: dict) -> dict:
    """Reuse the archived selected concurrency and verify the timing and goodput."""
    result = {}
    for layout, rows in archives.items():
        os.environ["GPU_LAYOUT"] = layout
        for trace in traces:
            for mean in (False, True):
                old = rows["gpu", trace, mean]
                conc = old["concurrency"]
                # part_b chooses the same frozen configuration; isolate the two layout caches.
                replay.RUNS = replay.EXP_DIR / f"gpu_{layout}" / "runs"
                new = replay.part_b("gpu", trace, [conc], mean)[0]
                for metric in ("median_tpot_ms", "p90_tpot_ms", "output_tok_s"):
                    assert math.isclose(new[metric], old[metric], rel_tol=1e-8), (layout, trace, mean, metric)
                assert new["median_tpot_ms"] <= replay.TPOT_MS
                tag = f"{layout}/{trace}/{'mean' if mean else 'trace'}"
                result[tag] = new
    replay.RUNS = replay.EXP_DIR / "runs"
    return result


def audit(row: dict, trace: Trace, table: dict) -> dict:
    selected = row["selected"]
    run = json.loads((replay.RUNS / f"{selected['run']}.json").read_text())
    assert run["decode_gpus_per_worker"] == table["chassis"]["chips"]
    expected = max(10 * row["concurrency"], 400) if row["mean"] else trace.requests
    assert run["completed_requests"] == expected
    assert row["median_tpot_ms"] <= replay.TPOT_MS
    failing = sorted(r["concurrency"] for r in row["runs"].values() if r["median_tpot_ms"] > replay.TPOT_MS)
    assert failing and 0 < failing[0] - row["concurrency"] <= max(1, int(0.03 * row["concurrency"]))
    return dict(qualified=selected["window_share"] >= 0.5 and trace.max_context <= table["max_context"]
                          and row["concurrency"] <= table["max_batch"],
                completed_requests=expected, first_failed_concurrency=failing[0])


def economic_ratios(throughput: float, design: dict, offer: dict) -> dict:
    return dict(throughput=throughput,
                per_purchase_dollar={scenario: throughput * price / design["price_usd"]
                                     for scenario, price in offer["price_usd"].items()},
                per_budget_watt=throughput * offer["power_w"] / design["power_w"])


def extended_bailian(directory: Path) -> dict:
    """Convert the fixed first 8,000 rows and verify the original 2,000-row prefix."""
    directory.mkdir(parents=True, exist_ok=True)
    traces = {}
    for name, stem in (("bltraceA", "traceA"), ("blcoder", "coder")):
        path = directory / f"{stem}_0_8000.jsonl"
        if not path.exists():
            with tempfile.TemporaryDirectory() as temp:
                csv = Path(temp) / "window.csv"
                with (BAILIAN / f"bailian_{stem}.csv").open() as source, csv.open("w") as window:
                    window.writelines(itertools.islice(source, 8001))
                converted = Path(temp) / path.name
                subprocess.run([sys.executable, str(CONVERTER), str(csv), str(converted), "1"], check=True)
                converted.replace(path)
        with path.open("rb") as extended:
            assert b"".join(itertools.islice(extended, 2000)) == replay.TRACES[name].read_bytes()
        traces[name] = path
    return traces


def replay_extended_gpu(traces: dict) -> dict:
    os.environ["GPU_LAYOUT"] = "dep8"
    points = {}
    for name, trace in traces.items():
        assert trace.requests == 8000
        for mean in (False, True):
            row = replay.goodput("gpu", name, mean, 256, include_runs=True)
            run = json.loads((replay.RUNS / f"{row['selected']['run']}.json").read_text())
            assert run["completed_requests"] == (max(10 * row["concurrency"], 400) if mean else trace.requests)
            assert run["decode_gpus_per_worker"] == 8
            points["gpu", name, mean] = row
    return points


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--smoke", action="store_true", help="verify one trace and concurrency before the full replay")
    mode.add_argument("--extended-bailian", action="store_true", help="run the registered longer-window sensitivity")
    args = parser.parse_args()
    os.chdir(replay.ROOT)
    gpu_archives = {"dep8": archive_rows(ARCHIVE), "tp8": archive_rows(ARCHIVE / "tp8")}
    old = gpu_archives["dep8"]
    tp8 = gpu_archives["tp8"]
    archives = json.loads((ARCHIVE / "part_b.json").read_text())
    traces = trace_inputs()
    diagnostic = {}
    for trace in traces:
        diagnostic[trace] = {name: serving_factor(old, name, trace) / serving_factor(tp8, "gpu", trace)
                             for name in DESIGNS}
        for name, value in diagnostic[trace].items():
            # The published diagnostic rounded each factor before dividing.
            assert abs(value - archives[trace]["adjusted_vs_tp8"][name]) <= 2e-4

    tables = make_tables()
    if args.smoke:
        for name in DESIGNS:
            for mode in MODES:
                replay.part_b(str(OUT / "tables" / f"{name}_{mode}.json"), "conv", [64])
        return

    from run_exp02 import GPU_PRICE, GPU_POWER_W
    ref = json.loads(Path("results/S1/gpu_ref.json").read_text())["qwen3_235b|fp8|35|mid"]
    gpu_offer = dict(price_usd=GPU_PRICE, power_w=GPU_POWER_W, steady_tok_s=ref["tok_s"])
    directory = OUT
    if args.extended_bailian:
        directory = OUT / "bailian_extended"
        replay.TRACES = extended_bailian(directory / "traces")
        traces = trace_inputs()
        replay.RUNS = directory / "runs"
        gpu_rows = replay_extended_gpu(traces)
        gpu_record = {f"dep8/{name}/{'mean' if mean else 'trace'}": row["selected"]
                      for (_, name, mean), row in gpu_rows.items()}
    else:
        gpu_rows = old
        gpu_record = reproduce_gpu(gpu_archives, traces)
    result = dict(grouped_tables=tables, trace_inputs={name: vars(t) for name, t in traces.items()},
                  archived_uniform_tp8_diagnostic=diagnostic, gpu_offer=gpu_offer, traces={},
                  gpu_reproduction=gpu_record)
    for trace, inputs in traces.items():
        gpu_factor = serving_factor(gpu_rows, "gpu", trace)
        gpu_trace_run = gpu_record[f"dep8/{trace}/trace"]
        gpu_mean_run = gpu_record[f"dep8/{trace}/mean"]
        trace_result = dict(gpu_factor=gpu_factor, gpu_trace_tok_s=gpu_trace_run["output_tok_s"],
                            gpu_qualified=min(gpu_trace_run["window_share"], gpu_mean_run["window_share"]) >= 0.5)
        for name, table in tables.items():
            modes = {}
            for mode in MODES:
                target = str(OUT / "tables" / f"{name}_{mode}.json")
                selected = {}
                for label, mean in (("mean", True), ("trace", False)):
                    point = replay.goodput(target, trace, mean, 200, include_runs=True)
                    selected[label] = {**point, **audit(point, inputs, table)}
                factor = selected["trace"]["output_tok_s"] / selected["mean"]["output_tok_s"]
                adj = factor / gpu_factor
                absolute = selected["trace"]["output_tok_s"] / trace_result["gpu_trace_tok_s"]
                modes[mode] = dict(**selected, factor=factor, adjustment=adj,
                                   aisim_ratios=economic_ratios(absolute, table["chassis"], gpu_offer),
                                   projected_ratios=economic_ratios(adj * table["steady_tok_s"] / ref["tok_s"],
                                                                    table["chassis"], gpu_offer))
            trace_result[name] = dict(**modes, slowest_vs_balanced_goodput=modes["slowest"]["trace"]["output_tok_s"]
                                                                        / modes["balanced"]["trace"]["output_tok_s"])
            if not args.extended_bailian:
                trace_result[name].update(
                    old_pooled_adjustment=serving_factor(old, name, trace) / gpu_factor,
                    balanced_vs_old_pooled_goodput=modes["balanced"]["trace"]["output_tok_s"]
                                                   / old[name, trace, False]["output_tok_s"],
                )
        result["traces"][trace] = trace_result
        write_json(directory / "analysis.json", result)


if __name__ == "__main__":
    main()
