"""Summarize GPU activity between consecutive decode steps in an EXP16 trace.

Usage: python3 -B tools/exp16_profile_summary.py results/EXP16/profile_{dense,moe}.json.gz
"""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import statistics
import sys


def busy_us(intervals):
    end = float("-inf")
    total = 0.0
    for start, stop in sorted(intervals):
        total += max(0.0, stop - max(start, end))
        end = max(end, stop)
    return total


def profile_summary(path):
    with gzip.open(path, "rt") as f:
        events = json.load(f)["traceEvents"]
    annotations = [e for e in events if e.get("ph") == "X" and e.get("name") == "exp16_execute_model"]
    steps = sorted((e for e in annotations if e.get("cat") == "user_annotation"), key=lambda e: e["ts"])
    gpu_steps = sum(e.get("cat") == "gpu_user_annotation" for e in annotations)
    graph_launches = sum(e.get("ph") == "X" and e.get("cat") == "cuda_runtime"
                         and e["name"].startswith("cudaGraphLaunch") for e in events)
    gpu = sorted((e for e in events if e.get("ph") == "X" and e.get("cat") in {"kernel", "gpu_memcpy", "gpu_memset"}),
                 key=lambda e: e["ts"])
    if len(steps) not in (32, 33) or gpu_steps != 32 or not graph_launches or not gpu:
        raise ValueError(f"Expected 32 profiled model calls, CUDA graph launches and GPU events in {path}")
    steps = steps[:gpu_steps]  # the engine can make a final empty CPU call to drain the request

    # The first call includes prefill. Piecewise graph capture can launch many graphs per step.
    steady = steps[2:-2]
    periods, busy, copies, n_kernels = [], [], [], []
    expensive = Counter()
    for step, following in zip(steady, steady[1:]):
        start, stop = step["ts"], following["ts"]
        gpu_window = [e for e in gpu if start <= e["ts"] + e["dur"] and e["ts"] < stop]
        periods.append(stop - start)
        busy.append(busy_us((max(start, e["ts"]), min(stop, e["ts"] + e["dur"])) for e in gpu_window))
        copies.append(sum(e["dur"] for e in gpu_window if e["cat"] == "gpu_memcpy"))
        kernels = [e for e in gpu_window if e["cat"] == "kernel"]
        n_kernels.append(len(kernels))
        for e in kernels:
            expensive[e["name"]] += min(stop, e["ts"] + e["dur"]) - max(start, e["ts"])
    return dict(
        trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        graph_launches=graph_launches, profiled_steps=len(steps), steady_intervals=len(periods),
        median_step_ms=statistics.median(periods) / 1e3,
        median_worker_call_ms=statistics.median(s["dur"] for s in steady[:-1]) / 1e3,
        median_gpu_active_ms=statistics.median(busy) / 1e3,
        median_gpu_inactive_ms=statistics.median(p - b for p, b in zip(periods, busy)) / 1e3,
        mean_gpu_active_ms=statistics.mean(busy) / 1e3,
        mean_gpu_inactive_ms=statistics.mean(p - b for p, b in zip(periods, busy)) / 1e3,
        median_memcpy_ms=statistics.median(copies) / 1e3,
        median_kernels=statistics.median(n_kernels),
        largest_kernels=[dict(name=k, mean_ms_per_step=v / len(periods) / 1e3) for k, v in expensive.most_common(8)],
    )


if __name__ == "__main__":
    print(json.dumps({Path(p).name: profile_summary(Path(p)) for p in sys.argv[1:]}, indent=1))
