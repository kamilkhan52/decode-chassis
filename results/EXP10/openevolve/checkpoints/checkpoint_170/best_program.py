"""UCIe-S custom DRAM (32 Gb, 0.565 Gb/mm2, 1.79 Tb/s/mm), 12 chips, 24 lanes, 197 FLOP/B, 9.84 TB/s per chip.
48 dies x 205 GB/s = 1.3441; 40 x 246 = 1.3625 (same power/die area, cheaper; V3.2-128k down, others up).
Test 36 x 273.3 (1.73 TB). Revert to 40 x 246 if V3.2-128k loses more than the cost saving gains."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 273.3, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 36, "flop_per_byte": 197, "serdes_lanes": 24, "chips": 12}
