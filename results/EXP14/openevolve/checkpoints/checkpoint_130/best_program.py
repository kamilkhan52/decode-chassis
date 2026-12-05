"""Custom GDDR7-class die (0.25 Gb/mm2, 120 GB/s), UCIe-S, 24 lanes, 48 x 20 Gbit/chip, 16 chips.
d2d 1.2 @ FLOP/B 274: 0.8373 (die 620.9 mm2, same at FLOP/B 270 -> edge-limited die).
Raise d2d to 1.79 (top of standard range) to shrink the edge-limited compute die;
FLOP/B 266 for power margin. Split weight-die + GDDR7-KV on 48 chips scored ~0.33."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 20, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 48, "flop_per_byte": 266, "serdes_lanes": 24, "chips": 16}
