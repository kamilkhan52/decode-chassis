"""HBM-class custom DRAM, 48 x 18 Gbit/chip, 24 lanes. 13@250 0.8573, 14@238 0.8856, 15@215 0.8799.
Prov kW ~ 1.42 + n*(0.373+0.00214*F) (slightly high). Try 14@244 (~13.95 kW). Fallback 14@238."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 18, "bit_density_gbit_mm2": 0.198,
                       "bandwidth_per_die_gbs": 150.0, "d2d_tbps_per_mm": 1.6},
            "units_per_chip": 48, "flop_per_byte": 244, "serdes_lanes": 24, "chips": 14}
