"""Custom 24 Gb DRAM dies on UCIe-S, 256 GB/s/die, 16/chip. 44 chips at 145 FLOP/byte: continue the 32->40 chip trend
(more aggregate bandwidth per watt); power est. ~13.8 kW (~1.19 kW fixed + ~0.286 kW/chip at 145)."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.431,
                       "bandwidth_per_die_gbs": 256, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 145, "serdes_lanes": 8, "chips": 44}
