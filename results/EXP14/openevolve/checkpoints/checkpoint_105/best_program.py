"""Custom GDDR7-class die (0.25 Gb/mm2, 120 GB/s), UCIe-S, d2d 1.2, 24 lanes, 48 x 20 Gbit/chip.
13 chips @365: 0.7799; 14 @325: 0.8025; 15 @300: 0.8026 (13.86 kW prov).
Split weights/GDDR7-KV design (48 chips) scored only 0.3331."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 20, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 1.2},
            "units_per_chip": 48, "flop_per_byte": 302, "serdes_lanes": 24, "chips": 15}
