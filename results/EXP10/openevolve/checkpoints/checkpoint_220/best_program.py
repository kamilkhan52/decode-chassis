"""Custom DRAM (32 Gb, 0.565 Gb/mm2, UCIe-S 1.79 Tb/s/mm), 12 chips x 35 dies, 197 F/B.
35x281 lanes: 25 1.3559 (278/195), 24 1.3671, 23 1.3688, 22 1.3697 (783.5 mm2, 13.87 kW).
Trying 21 lanes with freed power/area spent on 283 GB/s/die. 15x38x8: 1.0802."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 283, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 197, "serdes_lanes": 21, "chips": 12}
