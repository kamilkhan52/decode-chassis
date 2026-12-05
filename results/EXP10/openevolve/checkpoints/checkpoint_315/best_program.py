"""Custom DRAM 32 Gb, UCIe-S 1.79, 20 lanes, 13 chips (12 chips/35x286.2/196 F/B: 1.3791).
Dies x GB/s @170 F/B: 35x286.2 1.3929, 33x303.5 1.3951, 32x313 1.3955, 31x323.1 1.3952.
32x313.05 @170.5 1.3960 best (799.6 mm2, 13.99 kW prov).
Testing 32x313.1 @170.5 (est. ~799.86 mm2; unverified). Fallback: 32x313.05 @170.5."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 313.1, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 32, "flop_per_byte": 170.5, "serdes_lanes": 20, "chips": 13}
