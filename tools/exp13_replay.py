"""EXP13: serving-level replay with AISim (our branch with the chassis_table provider). Writes one YAML and one result
JSON per run under results/EXP13/runs/, skips runs whose result exists, and appends a summary line per run.

Part A: python3 -B tools/exp13_replay.py partA TABLE.json [--concurrency 0.5,1,1.5]
Part B: python3 -B tools/exp13_replay.py partB TABLE.json|gpu --trace conv|tool --conc 64,128,...
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
AISIM = ROOT / "ext" / "aisim-chassis" / "python" / "aisim" / ".venv" / "bin" / "aisim"
RUNS = ROOT / "results" / "EXP13" / "runs"
MODEL = "nvidia/DeepSeek-R1-NVFP4"
GPU_BACKEND = dict(backend="trtllm", backend_version="1.4.0rc2")
KV_BYTES = 35136
KV_GBS = 400
TRACES = {"conv": pathlib.Path.home() / "vidur-rl-aisim/data/Conv_0_2000_s4.8.jsonl",
          "tool": pathlib.Path.home() / "vidur-rl-aisim/data/Tool_4000_2000_s4.0.jsonl"}
PREFILL = dict(parallelism=dict(tensor=8, moe_expert=8, replicas=8))


def yaml_dump(obj, ind=0) -> str:
    """Tiny YAML writer (JSON-compatible flow values), enough for these configs."""
    out = []
    for k, v in obj.items():
        if isinstance(v, dict):
            out.append(" " * ind + f"{k}:")
            out.append(yaml_dump(v, ind + 2))
        else:
            out.append(" " * ind + f"{k}: {json.dumps(v)}")
    return "\n".join(out)


def chassis_decode(table_path: pathlib.Path, t: dict, max_seq: int) -> dict:
    prov = table_path.with_suffix(".provider.json")
    return dict(parallelism=dict(tensor=1, replicas=int(t["replicas"])),
                scheduler=dict(max_sequences=max_seq, max_batched_tokens=max(8192, max_seq)),
                kv_cache=dict(block_size=64, prefix_caching=False, bytes_per_token=KV_BYTES,
                              capacity=dict(type="fixed", bytes=int(t["kv_capacity_tokens_per_replica"] * KV_BYTES))),
                timing={"type": "chassis_table", "chassis_table_path": str(prov)})


def gpu_decode(max_seq: int) -> dict:
    return dict(parallelism=dict(attention_data=8, moe_expert=8, replicas=1),
                scheduler=dict(max_sequences=max_seq))


def config(decode: dict, source: dict, conc: int, n_req: int) -> dict:
    return dict(traffic=dict(source=source, load=dict(type="concurrency", concurrency=conc), stop=dict(requests=n_req)),
                engine=dict(model=MODEL, hardware="b300_sxm", **GPU_BACKEND, mode="disaggregated",
                            kv_transfer=dict(bytes_per_token=KV_BYTES, bandwidth_gb_per_second=KV_GBS),
                            workers=dict(prefill=PREFILL, decode=decode)))


def run(name: str, cfg: dict) -> dict:
    RUNS.mkdir(parents=True, exist_ok=True)
    y, j, e = RUNS / f"{name}.yaml", RUNS / f"{name}.json", RUNS / f"{name}.err"
    if j.exists() and j.stat().st_size > 0:
        return json.loads(j.read_text())
    y.write_text(yaml_dump(cfg) + "\n")
    env = dict(os.environ)
    p = subprocess.run(["nice", "-n", "10", str(AISIM), "predict", "-c", str(y), "--stack", "engine", "--output-dir",
                        str(RUNS / f"out_{name}"), "--overwrite", "--format", "json"],
                       capture_output=True, text=True, env=env, timeout=3600)
    e.write_text(p.stderr[-20000:])
    if p.returncode != 0:
        raise RuntimeError(f"{name}: exit {p.returncode}: {p.stderr[-1500:]}")
    txt = p.stdout
    r = json.loads(txt[txt.index("{"):])
    j.write_text(json.dumps(r))
    return r


def part_a(table_path: pathlib.Path, mults):
    t = json.loads(table_path.read_text())
    op = t["model_operating_point"]
    wl = t["workload"]
    rows = []
    for m in mults:
        b = max(1, int(round(op["batch_per_replica"] * m)))
        conc = b * int(t["replicas"])
        name = f"A_{table_path.stem}_c{conc}"
        src = dict(type="synthetic", input_tokens=wl["isl"], output_tokens=wl["osl"])
        r = run(name, config(chassis_decode(table_path, t, max(4 * b, 64)), src, conc, max(3 * conc, 48)))
        # The table's step time at this batch and the mean context of a full batch in steady state
        from importlib import import_module  # noqa: F401
        expect = interp(t["provider_config"], b, wl["isl"] + wl["osl"] / 2)
        rows.append(dict(run=name, batch_per_replica=b, concurrency=conc, aisim_median_tpot_ms=r["median_tpot_ms"],
                         table_ms=expect, err=r["median_tpot_ms"] / expect - 1))
        print(json.dumps(rows[-1]), flush=True)
    return rows


def interp(c: dict, batch: float, ctx: float) -> float:
    """Same bilinear rule as crates/core/src/chassis_table.rs."""
    def br(v, x):
        if len(v) == 1 or x <= v[0]:
            return 0, 0.0
        if x >= v[-1]:
            return len(v) - 2, 1.0
        i = max(k for k in range(len(v)) if v[k] <= x)
        return i, (x - v[i]) / (v[i + 1] - v[i])
    i, ti = br(c["batch"], batch)
    j, tj = br(c["context"], ctx)
    g = c["decode_ms"]
    lo = g[i][j] * (1 - tj) + g[i][j + 1] * tj
    hi = g[i + 1][j] * (1 - tj) + g[i + 1][j + 1] * tj
    return lo * (1 - ti) + hi * ti


def part_b(target: str, trace: str, concs, mean_lengths: bool = False):
    rows = []
    if mean_lengths:
        R = [json.loads(x) for x in TRACES[trace].read_text().splitlines()]
        src = dict(type="synthetic", input_tokens=int(round(sum(r["input_length"] for r in R) / len(R))),
                   output_tokens=int(round(sum(r["output_length"] for r in R) / len(R))))
    else:
        src = dict(type="trace", format="mooncake", paths=[str(TRACES[trace])], block_size=64)
    for conc in concs:
        if target == "gpu":
            dec, tag = gpu_decode(max(conc, 64)), "gpu"
        else:
            tp = pathlib.Path(target)
            dec, tag = chassis_decode(tp, json.loads(tp.read_text()), max(conc, 64)), tp.stem
        name = f"B_{tag}_{trace}{'_mean' if mean_lengths else ''}_c{conc}"
        n_req = 2000 if not mean_lengths else max(3 * conc, 96)
        r = run(name, config(dec, src, conc, n_req))
        rows.append(dict(run=name, concurrency=conc, median_tpot_ms=r["median_tpot_ms"], p90_tpot_ms=r.get("p90_tpot_ms"),
                         output_tok_s=r["output_throughput_tok_s"]))
        print(json.dumps(rows[-1]), flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=["partA", "partB"])
    ap.add_argument("target")
    ap.add_argument("--mult", default="0.5,1,1.5")
    ap.add_argument("--trace", default="conv")
    ap.add_argument("--conc", default="64,128,256")
    ap.add_argument("--mean", action="store_true")
    a = ap.parse_args()
    out = ROOT / "results" / "EXP13" / "summary.jsonl"
    rows = (part_a(pathlib.Path(a.target), [float(x) for x in a.mult.split(",")]) if a.part == "partA"
            else part_b(a.target, a.trace, [int(x) for x in a.conc.split(",")], a.mean))
    with out.open("a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    sys.exit(main())
