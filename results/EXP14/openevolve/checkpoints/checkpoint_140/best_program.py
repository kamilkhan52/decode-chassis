"""Custom DRAM, 48 dies/chip, 24 lanes. Best measured: 0.25 Gb/mm2, 120 GB/s, UCIe-S 1.2,
17 Gbit @338, 14 chips -> 0.8115 (16 Gbit 0.8108, 18 0.8103, 20 0.8037; GDDR7 best 0.5591).
Experiment (unverified): HBM-class datapath (0.198 Gb/mm2, 150 GB/s, +25% BW/die), 18 Gbit,
13 chips -> 93.6 TB/s, 1.40 TB; FLOP/B 250 to stay under provisioning; d2d 1.6 for edge.
Fallback: the 17 Gbit @338 design above."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 18, "bit_density_gbit_mm2": 0.198,
                       "bandwidth_per_die_gbs": 150.0, "d2d_tbps_per_mm": 1.6},
            "units_per_chip": 48, "flop_per_byte": 250, "serdes_lanes": 24, "chips": 13}
