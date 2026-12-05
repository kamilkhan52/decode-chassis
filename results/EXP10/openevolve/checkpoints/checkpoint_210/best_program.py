"""UCIe-S custom DRAM (32 Gb, 0.565 Gb/mm2, 1.79 Tb/s/mm), 12 chips, 197 FLOP/B, 9.84 TB/s per chip.
Dies x GB/s (24 lanes): 48x205 = 1.3441; 40x246 = 1.3625; 36x273.3 = 1.3672; 35x281.1 = 1.3674 (best); 34x289.4 = 1.3671.
Testing 35x281.1 with 22 lanes (less SerDes cost/power/area). Fall back to 24 lanes if lower. UCIe-A tops out ~1.118."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 281.1, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 197, "serdes_lanes": 22, "chips": 12}
