"""Custom GDDR7-class die (0.25 Gb/mm2, 120 GB/s), UCIe-S, d2d 1.2, 24 lanes, 48 x 20 Gbit/chip, 15 chips.
FLOP/B 300: 0.8026, 302: 0.8032 (13.91 kW prov). Fit: prov ~0.332 kW/chip + 0.00197 kW/(chip*FLOP/B),
so 304 -> ~13.97 kW. 32 dies x 20 chips family plateaued at 0.649."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 20, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 1.2},
            "units_per_chip": 48, "flop_per_byte": 304, "serdes_lanes": 24, "chips": 15}
