"""Custom 24 Gb DRAM dies on a UCIe-S-class link, 256 GB/s per die, 16 per chip. 36 chips (2^2*3^2, factors cleanly
into parallel groups) for more amortisation of fixed chassis cost; compute trimmed to 210 FLOP/byte so power stays
~13.7 kW (fit from prior runs: ~1.24 kW fixed + ~0.345 kW/chip at 210)."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.431,
                       "bandwidth_per_die_gbs": 256, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 210, "serdes_lanes": 8, "chips": 36}
