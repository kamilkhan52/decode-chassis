"""Seed: a custom DRAM die on a silicon interposer (UCIe-A class, at the DRAM-process edge-density cap).
v4.1 (2026-12-05 session 9): per-die bandwidth capped by the column path, and every die must sit within UCIe-A's 2 mm reach,
so only one ring of dies fits around the chip. The best point of a small sweep (0.059) is kept as a reference; the family
is effectively closed. v4.2 (session 10): edge density 5.27 -> 3.2 Tb/s/mm, the DRAM-process link cap, and ring 0 loses the SerDes edge; re-sized by a 540-point sweep (best 0.068: 3 dies, 4 lanes, 128 chips). Earlier versions (410 GB/s per die, 32 dies) are in seeds/v3/ and seeds/v1/."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "advanced", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.198,
                       "bandwidth_per_die_gbs": 150.0, "d2d_tbps_per_mm": 3.2},
            "units_per_chip": 3, "flop_per_byte": 320, "serdes_lanes": 4, "chips": 128}
