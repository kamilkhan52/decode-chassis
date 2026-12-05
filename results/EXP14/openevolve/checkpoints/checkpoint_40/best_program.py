"""Custom GDDR7-class DRAM die (0.25 Gb/mm2, 120 GB/s), UCIe-S; 32 dies/chip, 20 chips.
FLOP/B 335: provisioned power ~13.98 kW (~0.0233 kW per FLOP/B unit), just under 14."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 32, "flop_per_byte": 335, "serdes_lanes": 24, "chips": 20}
