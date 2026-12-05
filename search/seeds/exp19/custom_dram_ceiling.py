"""EXP14's corrected leader, copied exactly as the optimistic EXP19 warm start."""


def design():
    return {
        "memory": "custom_dram",
        "device": {
            "package": "standard",
            "die_capacity_gbit": 18,
            "bit_density_gbit_mm2": 0.25,
            "bandwidth_per_die_gbs": 120,
            "d2d_tbps_per_mm": 1.79,
        },
        "units_per_chip": 48,
        "serdes_lanes": 24,
        "chips": 13,
        "flop_per_byte": 365,
    }
