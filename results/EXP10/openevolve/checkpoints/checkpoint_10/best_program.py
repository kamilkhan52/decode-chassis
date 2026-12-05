"""Seed: custom DRAM dies on a silicon interposer (UCIe-A class, 5 Tb/s per mm), 410 GB/s per die (the activation-limited
ceiling of a 2 KB-page die), 8 dies around each chip: an HBM-like bandwidth density without through-silicon vias.
v2 (2026-12-05): 28 chips at 150 FLOP per byte instead of 32 at 300, to meet the power-provisioning rule (9.9 kW with
unfavourable energy inputs; v1 in seeds/v1/)."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "advanced", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 410, "d2d_tbps_per_mm": 5.0},
            "units_per_chip": 14, "flop_per_byte": 88, "serdes_lanes": 8, "chips": 32}
