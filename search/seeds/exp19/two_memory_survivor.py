"""EXP14's best corrected two-memory design for the split-memory island."""


def design():
    return {
        "memory": "custom_dram",
        "device": {
            "package": "standard",
            "die_capacity_gbit": 12,
            "bit_density_gbit_mm2": 0.25,
            "bandwidth_per_die_gbs": 120,
            "d2d_tbps_per_mm": 0.9,
        },
        "units_per_chip": 14,
        "serdes_lanes": 8,
        "chips": 48,
        "flop_per_byte": 150,
        "second_memory": {
            "memory": "gddr7",
            "pin_rate_gbps": 28,
            "capacity_gb_per_unit": 6,
            "units_per_chip": 6,
        },
        "placement": "latent",
    }
