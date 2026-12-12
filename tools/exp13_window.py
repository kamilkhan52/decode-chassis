"""EXP13: steady-window decode throughput and TPOT from AISim per-request records (requests.jsonl).

Window = [time when 10 % of requests have finished, time of the last arrival]; inside it the closed loop is full, so
the ramp-up and the drain at the end (which weigh much more when concurrency is a large share of the request count)
are excluded. Output tokens are spread uniformly between each request's first and last token. TPOT = median itl_ms of
requests whose first token falls inside the window.
"""
from __future__ import annotations

import json
import statistics
import sys


def window_stats(path: str) -> dict:
    R = [json.loads(x) for x in open(path)]
    R = [r for r in R if r.get("last_token_ms") is not None and r.get("first_token_ms") is not None]
    ends = sorted(r["last_token_ms"] for r in R)
    ta = ends[int(0.10 * len(ends))]
    tb = max(r["arrival_time_ms"] for r in R)
    if tb <= ta:
        # Empty window (concurrency close to the trace's request count: the last arrival comes before 10 % have
        # finished). Report NaN so goodput treats it as not measurable (EXP43 HBM4 KeyError, fixed 2026-12-11).
        return dict(window_ms=0.0, window_share=0.0, tok_s=float("nan"), median_tpot_ms=float("nan"),
                    p90_tpot_ms=float("nan"), n=len(R), n_window=0)
    tok = 0.0
    for r in R:
        f, l, n = r["first_token_ms"], r["last_token_ms"], r["output_length"]
        if n <= 1 or l <= f:
            tok += n if ta <= f <= tb else 0
            continue
        ov = max(0.0, min(l, tb) - max(f, ta))
        tok += 1 * (ta <= f <= tb) + (n - 1) * ov / (l - f)
    itl = [r["itl_ms"] for r in R if ta <= r["first_token_ms"] <= tb and r.get("itl_ms") and r["output_length"] > 1]
    # EXP51: TTFT of requests arriving inside the steady window (no start-up burst); additive keys
    tt = sorted(r["first_token_ms"] - r["arrival_time_ms"] for r in R if ta <= r["arrival_time_ms"] <= tb)
    pc = (lambda q: tt[min(len(tt) - 1, int(q * len(tt)))] if tt else float("nan"))
    return dict(win_p50_ttft_ms=pc(0.50), win_p90_ttft_ms=pc(0.90), win_p99_ttft_ms=pc(0.99), n_win_arrivals=len(tt),
                window_ms=tb - ta, window_share=(tb - ta) / ends[-1], tok_s=tok / ((tb - ta) / 1e3),
                median_tpot_ms=statistics.median(itl) if itl else float("nan"),
                p90_tpot_ms=sorted(itl)[int(0.9 * len(itl))] if itl else float("nan"), n=len(R), n_window=len(itl))


if __name__ == "__main__":
    print(json.dumps(window_stats(sys.argv[1]), indent=1))
