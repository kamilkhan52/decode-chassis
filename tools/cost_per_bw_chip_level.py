"""Plan 2.5 (completion): cost per GB/s of memory bandwidth at chip level, i.e. memory devices plus the silicon, package
and board the interface costs on the compute chip (PHY area and, for pad-limited dies, the die edge), for each memory type
in the v3 inputs and for the search's custom DRAM die.

For each memory option, one chip at 200 FP8 FLOP per byte with 8 SerDes lanes carries as many memory units as fit an 800 mm2
die (or the type's unit limit); the cost per GB/s is (chip price + memory + board share) / chip bandwidth, at mid inputs and
the reference prices. [model] model/chassis.py `build`, data/chassis_inputs_v3.yaml, search/device.py.

Usage: python3 -B tools/cost_per_bw_chip_level.py  -> results/S1/cost_per_bw_chip_level.json and a printed table
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from search import evaluator as E  # noqa: E402
import model.chassis as Ch  # noqa: E402

FPB, LANES = 200, 8
OPTIONS = [
    ("GDDR7, 2 GB devices", dict(memory="gddr7", pin_rate_gbps=30.0, capacity_gb_per_unit=2), 16),
    ("GDDR7, 6 GB (clamshell)", dict(memory="gddr7", pin_rate_gbps=30.0, capacity_gb_per_unit=6), 16),
    ("LPDDR5X x16, 4 GB", dict(memory="lpddr5x", pin_rate_gbps=10.7, capacity_gb_per_unit=4), 64),
    ("LPDDR5X x16, 16 GB", dict(memory="lpddr5x", pin_rate_gbps=10.7, capacity_gb_per_unit=16), 64),
    ("SOCAMM2, 96 GB", dict(memory="socamm2", pin_rate_gbps=9.6, capacity_gb_per_unit=96), 8),
    ("DDR5 RDIMM 6400, 32 GB", dict(memory="ddr5_rdimm", pin_rate_gbps=6.4, capacity_gb_per_unit=32), 12),
]
CUSTOM = lambda pkg, d2d, dens=0.431, cap=24, bw=256: dict(memory="custom_dram", device=dict(
    package=pkg, die_capacity_gbit=cap, bit_density_gbit_mm2=dens, bandwidth_per_die_gbs=bw, d2d_tbps_per_mm=d2d))
OPTIONS += [
    ("Custom DRAM die, UCIe-S 0.9 Tb/s/mm (typical)", CUSTOM("standard", 0.9), 64),
    ("Custom DRAM die, UCIe-S 1.79 Tb/s/mm (envelope high)", CUSTOM("standard", 1.79), 64),
    ("Custom DRAM die, UCIe-S 1.79, 32 Gb at 0.565 Gb/mm2", CUSTOM("standard", 1.79, 0.565, 32, 205), 64),
    ("Custom DRAM die, interposer UCIe-A 4 Tb/s/mm", CUSTOM("advanced", 4.0, bw=410), 64),
]


def best_fit(base: dict, umax: int):
    """Largest unit count whose chip builds (die <= 800 mm2, package limit), at one chip per box (no power cap issue)."""
    for u in range(umax, 0, -1):
        d = E.validate(dict(base, units_per_chip=u, flop_per_byte=FPB, serdes_lanes=LANES, chips=2))
        b, I = E.build_design(d, uncapped=True)
        if b is not None:
            return u, d, b
    return 0, None, None


def main():
    rows = []
    for label, base, umax in OPTIONS:
        u, d, b = best_fit(base, umax)
        if not b:
            print(f"{label}: does not fit")
            continue
        n = d["chips"]
        chip_bw = b["bw_total_tbs"] * 1e3 / n                        # GB/s per chip
        p = {k: v / n for k, v in b["parts"].items()}
        mem = p["memory"]
        chip = p["chips"]
        board = p["boards"]
        per = lambda x: x / chip_bw
        r = dict(label=label, units=u, die_mm2=round(b["die_mm2"]), pad_limited=b["pad_limited"],
                 chip_gbs=round(chip_bw), chip_gb=round(b["mem_gb_total"] / n),
                 usd_per_gbs_memory=round(per(mem), 3), usd_per_gbs_chip=round(per(chip), 3),
                 usd_per_gbs_board=round(per(board), 3), usd_per_gbs_total=round(per(mem + chip + board), 3),
                 usd_per_gb_memory=round(mem / (b["mem_gb_total"] / n), 2), w_per_tbs=round(b["chip_w"] / chip_bw * 1e3))
        rows.append(r)
        print(f"{label:52s} {u:3d} units die {r['die_mm2']:4d} mm2{' (edge)' if r['pad_limited'] else '       '} "
              f"{r['chip_gbs']:6d} GB/s {r['chip_gb']:5d} GB | $/(GB/s): memory {r['usd_per_gbs_memory']:.2f} chip "
              f"{r['usd_per_gbs_chip']:.2f} board {r['usd_per_gbs_board']:.2f} total {r['usd_per_gbs_total']:.2f} | "
              f"$/GB {r['usd_per_gb_memory']:.1f}")
    out = ROOT / "results" / "S1" / "cost_per_bw_chip_level.json"
    out.write_text(json.dumps(dict(fpb=FPB, lanes=LANES, rows=rows), indent=1))


if __name__ == "__main__":
    main()
