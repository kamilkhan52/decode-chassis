"""UCIe-S custom DRAM, 12 chips x 35 dies, 197 FLOP/B, 20 lanes. Best measured: 285.5 GB/s = 1.3781
(795.9 mm2, 13.96 kW prov.). Testing 286.0 GB/s (est. ~798.5 mm2, ~13.98 kW); fall back to 285.5.
UCIe-A (28 dies x 410 GB/s, 20 chips, 60 FLOP/B) = 1.085."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 286.0, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 197, "serdes_lanes": 20, "chips": 12}
