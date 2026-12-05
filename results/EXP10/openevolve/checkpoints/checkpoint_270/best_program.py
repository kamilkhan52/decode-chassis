"""UCIe-S custom DRAM, 12 chips x 35 dies, 197 FLOP/B, 20 lanes. Measured: 286.0 GB/s = 1.3791
(798.5 mm2, 13.98 kW prov.); 285.5 = 1.3781; 22 lanes @ 281.1 = 1.3699; 19 @ 287 = 1.3785.
Testing 286.2 GB/s (extrapolated ~799.5 mm2, ~13.988 kW); fall back to 286.0 if infeasible."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 286.2, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 197, "serdes_lanes": 20, "chips": 12}
