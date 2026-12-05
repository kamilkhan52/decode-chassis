"""24 Gb custom DRAM dies on UCIe-S, 256 GB/s each, 16 per chip; 32 chips (~13.2 kW est.: ~1.17 kW fixed +
~0.377 kW/chip at 240 FLOP/byte) to amortise fixed chassis cost further and add KV capacity for DeepSeek."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.431,
                       "bandwidth_per_die_gbs": 256, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 240, "serdes_lanes": 8, "chips": 32}
