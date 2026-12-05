"""Custom DRAM (32 Gb dies, 0.565 Gb/mm2, UCIe-S at 1.79 Tb/s/mm), 205 GB/s per die, 190 FLOP/byte.
Same totals as the 16x36 design (576 dies = 2.3 TB, ~118 TB/s) consolidated onto 12 chips x 48 dies
(9.8 TB/s, 192 GB per chip) to cut per-chip overhead further; est. ~650 mm2 compute die."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 205, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 48, "flop_per_byte": 190, "serdes_lanes": 8, "chips": 12}
