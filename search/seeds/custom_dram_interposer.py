"""Seed: custom DRAM dies on a silicon interposer (UCIe-A class, 5 Tb/s per mm), 410 GB/s per die (the activation-limited
ceiling of a 2 KB-page die), 8 dies around each chip: an HBM-like bandwidth density without through-silicon vias."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "advanced", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.431,
                       "bandwidth_per_die_gbs": 410, "d2d_tbps_per_mm": 5.0},
            "units_per_chip": 8, "flop_per_byte": 300, "serdes_lanes": 8, "chips": 32}
