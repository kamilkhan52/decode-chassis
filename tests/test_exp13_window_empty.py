"""Empty steady window (EXP43 HBM4 KeyError): window_stats must return NaN TPOTs, and goodput must stop there."""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import exp13_window  # noqa: E402
import exp13_replay as rp  # noqa: E402


def test_empty_window_has_nan_p90(tmp_path):
    f = tmp_path / "requests.jsonl"
    # Every request arrives at t=0 and finishes later: last arrival precedes the 10 % finish time.
    f.write_text("\n".join(json.dumps(dict(arrival_time_ms=0.0, first_token_ms=10.0 + i, last_token_ms=100.0 + i,
                                           output_length=5, itl_ms=20.0)) for i in range(20)))
    w = exp13_window.window_stats(str(f))
    assert w["window_ms"] == 0.0 and math.isnan(w["p90_tpot_ms"]) and math.isnan(w["median_tpot_ms"])


def test_goodput_stops_at_empty_window(monkeypatch):
    # TPOT never fails; windows go empty from concurrency 1800 (2,000-request trace).
    def fake(target, trace, concs, mean=False):
        c = concs[0]
        nan = float("nan")
        return [dict(run=f"c{c}", concurrency=c, median_tpot_ms=26.0 if c < 1800 else nan,
                     p90_tpot_ms=27.0 if c < 1800 else nan, output_tok_s=5800.0 if c < 1800 else nan)]
    monkeypatch.setattr(rp, "part_b", fake)
    g = rp.goodput("x", "conv", False, 264)
    assert 1700 <= g["concurrency"] < 1800 and g["window_capped"] and g["output_tok_s"] == 5800.0
