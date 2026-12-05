"""Custom GDDR7-class DRAM die (0.25 Gb/mm2, 120 GB/s), UCIe-S, d2d 1.2, 24 lanes, 48 x 20 Gbit/chip.
13 chips @ FLOP/B 340: 0.7797 (13.11 kW prov); @ 365: 0.7799 -> compute is not the bottleneck.
16 x 40 x 32 Gbit scored 0 (package area). Trade FLOP/B for a 14th chip: +7.7% BW and capacity,
est. ~13.75 kW provisioned at FLOP/B 325."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 20, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 1.2},
            "units_per_chip": 48, "flop_per_byte": 325, "serdes_lanes": 24, "chips": 14}
