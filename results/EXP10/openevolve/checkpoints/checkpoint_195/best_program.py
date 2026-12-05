"""UCIe-S custom DRAM (32 Gb, 0.565 Gb/mm2, 1.79 Tb/s/mm), 12 chips, 24 lanes, 197 FLOP/B, 9.84 TB/s per chip.
Dies x GB/s: 48 x 205 = 1.3441; 40 x 246 = 1.3625; 36 x 273.3 = 1.3672; 34 x 289.4 = 1.3671.
Testing 35 x 281.1 (top of the flat region). Fall back to 36 x 273.3 if lower. UCIe-A variants top out ~1.118."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 281.1, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 197, "serdes_lanes": 24, "chips": 12}
