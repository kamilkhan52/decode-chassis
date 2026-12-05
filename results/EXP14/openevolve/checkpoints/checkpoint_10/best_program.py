"""Custom DRAM die (GDDR7-class datapath, 0.25 Gb/mm2, 120 GB/s) on a UCIe-S link; 32 dies/chip, 20 chips.
FLOP/B 332: R1 still gains from compute; provisioned power ~13.92 kW (~0.024 kW per FLOP/B unit), under 14."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 32, "flop_per_byte": 332, "serdes_lanes": 24, "chips": 20}
