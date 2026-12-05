"""Custom 24 Gb DRAM dies on UCIe-S, 256 GB/s/die, 16/chip. 40 chips (2^3*5) for more fixed-cost amortisation; compute
trimmed to 175 FLOP/byte so power stays ~13.8 kW (fit: ~1.19 kW fixed + ~0.3475 kW/chip at 210, ~0.94 W per FLOP/byte)."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.431,
                       "bandwidth_per_die_gbs": 256, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 175, "serdes_lanes": 8, "chips": 40}
