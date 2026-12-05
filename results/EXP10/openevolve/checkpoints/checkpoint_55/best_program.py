"""Custom DRAM (32 Gb dies, 0.565 Gb/mm2, UCIe-S at 1.79 Tb/s/mm), 205 GB/s per die, 190 FLOP/byte.
12 chips x 48 dies (576 dies = 2.3 TB, ~118 TB/s): best layout so far (1.132; 12.99 kW provisioned, < 14 kW).
12 SerDes lanes instead of 8 to relieve MoE all-to-all for DeepSeek/Qwen (the weak ratios); die ~710 mm2
is edge-bound, ~6 mm of perimeter headroom to 800 mm2."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 205, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 48, "flop_per_byte": 190, "serdes_lanes": 12, "chips": 12}
