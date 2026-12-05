"""Toy evaluator for the S0 dry run. Score = bandwidth per dollar with a power cap; out-of-envelope values score 0.
Bandwidth = channels x chips x 32 GB/s; cost = chips x (50 + 10 x channels); power = chips x (5 + 2 x channels) <= 300 W.
Envelope: channels 1..16, chips 1..64 (integers). Bandwidth per dollar = 32 ch / (50 + 10 ch), so the optimum is 16 channels per chip (2.44) at any chip count."""
import importlib.util
import math


def evaluate(program_path):
    try:
        spec = importlib.util.spec_from_file_location("cand", program_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        d = mod.design()
        ch, n = int(d["channels"]), int(d["chips"])
    except Exception as e:
        return {"combined_score": 0.0, "error": str(e)[:200]}
    if not (1 <= ch <= 16 and 1 <= n <= 64) or n * (5 + 2 * ch) > 300:
        return {"combined_score": 0.0, "channels_bin": 0.0, "chips_bin": 0.0}
    bw, cost = ch * n * 32, n * (50 + 10 * ch)
    return {"combined_score": bw / cost, "bandwidth": bw, "cost": cost,
            "channels_bin": ch / 16, "chips_bin": n / 64}
