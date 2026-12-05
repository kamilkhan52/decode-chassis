"""Seed: a custom DRAM die on a silicon interposer (UCIe-A class, typical edge density).
v4 (2026-12-05 session 9): per-die bandwidth capped by the column path; the best interposer point of the S3 v4 grid that
is buildable under unfavourable inputs (0.340). Earlier versions (410 GB/s per die) are in seeds/v3/ and seeds/v1/."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "advanced", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 51.2, "d2d_tbps_per_mm": 5.27},
            "units_per_chip": 32, "flop_per_byte": 320, "serdes_lanes": 24, "chips": 32}
