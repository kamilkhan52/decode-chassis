"""Custom DRAM seed at typical organic-package link density.

The robust typical point of the post-EXP14 v4.2 sensitivity grid (results/S3/reopt_v42).
The original EXP14 seed is preserved in exp14/custom_dram_v41.py.
"""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 320, "serdes_lanes": 24, "chips": 32}
