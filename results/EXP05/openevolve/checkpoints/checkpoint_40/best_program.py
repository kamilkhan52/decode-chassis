"""Custom 24 Gb DRAM dies on a UCIe-S-class link, 256 GB/s per die, 16 per chip. 32 chips: 28 -> 30 helped DeepSeek and
Qwen but hurt Llama (30 does not split into power-of-two parallel groups); 32 keeps the capacity/bandwidth gain with a
clean layout, ~12.8 kW expected. Compute at the 225 FLOP/byte compromise."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.431,
                       "bandwidth_per_die_gbs": 256, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 225, "serdes_lanes": 8, "chips": 32}
