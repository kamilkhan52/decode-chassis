"""UCIe-S custom DRAM (32 Gb, 0.565 Gb/mm2, 1.79 Tb/s/mm), 20 lanes, ~10.0 TB/s/chip.
Measured: 12 chips/197 F/B 35x286.25 1.3797; 13 chips/170 F/B: 35x286.2 1.3929,
34x294.6 1.3943 best (799.4 mm2, 13.97 kW prov); 14/145 1.3824.
Trying 13/170 with 33x303.5 (unverified). Fallback: 13/170 with 34x294.6."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 303.5, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 33, "flop_per_byte": 170, "serdes_lanes": 20, "chips": 13}
