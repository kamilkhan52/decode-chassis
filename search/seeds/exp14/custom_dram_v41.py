"""Seed: a custom DRAM die on a UCIe-S-class die-to-die link (organic substrate).
v4 (2026-12-05 session 9): per-die bandwidth is capped by the column path (search/device.py COLUMN_PATH), so the die
trades density for a GDDR7-class datapath: 0.25 Gb/mm2, 120 GB/s, 32 dies per chip, edge density at the typical 0.9.
The best point of the S3 v4 grid that is also buildable under unfavourable inputs (results/S3/reopt_v4, 0.644).
Earlier versions (256 GB/s from a DDR5-density die, inadmissible under v4) are in seeds/v3/ and seeds/v1/."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 32, "flop_per_byte": 320, "serdes_lanes": 24, "chips": 20}
