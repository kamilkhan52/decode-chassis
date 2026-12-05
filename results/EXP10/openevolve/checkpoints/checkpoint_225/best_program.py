"""Custom DRAM (32 Gb, 0.565 Gb/mm2, UCIe-S 1.79 Tb/s/mm), 12 chips x 35 dies, 197 F/B.
Lanes (GB/s/die): 24 (281) 1.3671, 22 (281) 1.3697, 21 (283) 1.3741 (788.4 mm2, 13.91 kW).
~5.4 mm2 and ~0.045 kW per lane; ~5 mm2, ~0.045 kW per +1 GB/s/die. Trying 20 lanes, 285."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 285, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 197, "serdes_lanes": 20, "chips": 12}
