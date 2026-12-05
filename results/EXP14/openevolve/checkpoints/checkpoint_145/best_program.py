"""HBM-class custom DRAM (0.198 Gb/mm2, 150 GB/s/die), UCIe-S 1.6, 48 x 18 Gbit dies/chip, 24 lanes.
Best measured: 13 chips @250 -> 0.8573 (13.22 kW prov.). Fit: prov kW ~ 1.42 + n*(0.373+0.00214*FLOP/B).
Experiment: 14 chips @238 (~13.75 kW est.), +7.7% BW/capacity. Fallback: 13 @250."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 18, "bit_density_gbit_mm2": 0.198,
                       "bandwidth_per_die_gbs": 150.0, "d2d_tbps_per_mm": 1.6},
            "units_per_chip": 48, "flop_per_byte": 238, "serdes_lanes": 24, "chips": 14}
