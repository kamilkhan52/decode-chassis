"""Seed: a custom DRAM die on a silicon interposer (UCIe-A class, typical edge density).
v4.1 (2026-12-05 session 9): per-die bandwidth capped by the column path, and every die must sit within UCIe-A's 2 mm reach,
so only one ring of dies fits around the chip. The best point of a small sweep (0.059) is kept as a reference; the family
is effectively closed. Earlier versions (410 GB/s per die, 32 dies) are in seeds/v3/ and seeds/v1/."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "advanced", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.198,
                       "bandwidth_per_die_gbs": 150.0, "d2d_tbps_per_mm": 5.27},
            "units_per_chip": 4, "flop_per_byte": 320, "serdes_lanes": 24, "chips": 64}
