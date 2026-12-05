"""24 Gb custom DRAM dies on UCIe-S, 256 GB/s each, 16 per chip; 26 chips to use power headroom (~10 of 14 kW) and
amortise fixed chassis cost; compute held at the 225 FLOP/byte optimum found at 24 chips."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.431,
                       "bandwidth_per_die_gbs": 256, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 225, "serdes_lanes": 8, "chips": 26}
