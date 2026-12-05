"""24 Gb custom DRAM dies on UCIe-S, 256 GB/s each, 16/chip; 28 chips to use more of the 14 kW and amortise fixed
chassis cost (24 -> 26 chips improved the score); compute held at the 225 FLOP/byte compromise."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.431,
                       "bandwidth_per_die_gbs": 256, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 225, "serdes_lanes": 8, "chips": 28}
