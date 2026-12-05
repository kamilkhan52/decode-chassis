"""UCIe-S custom DRAM, 12 chips x 35 dies, 197 FLOP/B. Best measured: 284 GB/s @ 21 lanes = 1.3763
(793.6 mm2, 13.95 kW prov.). Testing 20 lanes (-5.4 mm2, -0.05 kW) reinvested in 285.5 GB/s/die
(est. ~796 mm2, ~13.96 kW). Fall back to 284 @ 21 lanes if lower."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 285.5, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 197, "serdes_lanes": 20, "chips": 12}
