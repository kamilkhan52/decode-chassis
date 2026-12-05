"""Memory-device cost per unit of bandwidth: $/(GB/s) = $/GB x sweep time.

Sweep time = smallest practical capacity per bandwidth unit (GB / (GB/s) = seconds to read the device once).
Decode wants sweep time near bandwidth-efficiency x time per token (20-50 ms), because capacity beyond that
is not read in a step (see model/decode_step.py). A memory whose smallest unit sweeps in 0.3 s pays for
10x more gigabytes per GB/s than decode can use.
"""
from __future__ import annotations

import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
INPUTS = ROOT / "data" / "memory_cost_inputs.yaml"


def table(path: pathlib.Path = INPUTS) -> list[dict]:
    d = yaml.safe_load(path.read_text())["memories"]
    rows = []
    for key, m in d.items():
        sweep = m["unit_gb"] / m["unit_gbs"]
        p = m["usd_per_gb"]
        rows.append(dict(key=key, label=m["label"], sweep_ms=sweep * 1e3,
                         low=p["low"] * sweep, mid=p["mid"] * sweep, high=p["high"] * sweep,
                         usd_per_gb_mid=p["mid"], tag=p["tag"]))
    return rows


if __name__ == "__main__":
    rows = table()
    hbm = next(r for r in rows if r["key"] == "hbm3e_12h")["mid"]
    print(f"{'memory':<62}{'sweep ms':>9}{'$/GB mid':>9}{'$/(GB/s) low':>13}{'mid':>7}{'high':>7}{'x HBM':>7}")
    for r in rows:
        print(f"{r['label']:<62}{r['sweep_ms']:>9.0f}{r['usd_per_gb_mid']:>9.0f}{r['low']:>13.2f}"
              f"{r['mid']:>7.2f}{r['high']:>7.2f}{r['mid']/hbm:>7.1f}")
