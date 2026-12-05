"""Custom DRAM 32 Gb, UCIe-S 1.79, 20 lanes, 13 chips/170 F/B, ~10.0 TB/s/chip.
Dies x GB/s: 35x286.2 1.3929, 34x294.6 1.3943, 33x303.5 1.3951 best.
Trying 32x313 (unverified). Fallback: 33x303.5."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 313.0, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 32, "flop_per_byte": 170, "serdes_lanes": 20, "chips": 13}
