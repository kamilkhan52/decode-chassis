"""Seed: a custom DRAM die (DDR5-class process, 24 Gb) attached to the chip by a UCIe-S-class die-to-die link on an
organic substrate, 256 GB/s per die (the activation-limited ceiling of a 1 KB-page die), 16 dies per chip.
v2 (2026-12-05): 200 FLOP per byte instead of 300, to meet the power-provisioning rule (11.9 kW with unfavourable
energy inputs; v1 in seeds/v1/)."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.431,
                       "bandwidth_per_die_gbs": 256, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 200, "serdes_lanes": 8, "chips": 24}
