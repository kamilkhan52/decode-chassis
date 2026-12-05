"""UCIe-S custom DRAM, 12 chips, 24 lanes, 197 FLOP/B. Baseline 48 dies x 205 GB/s = 1.3441 (13.97 kW, 795 mm2).
Test: same 9.84 TB/s per chip (same compute-die edge) from 40 dies x 246 GB/s -> fewer DRAM dies, less cost/power,
1.92 TB instead of 2.30 TB. Revert to 48 x 205 if R1 / V3.2-128k lose more than the cost saving gains."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 246, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 40, "flop_per_byte": 197, "serdes_lanes": 24, "chips": 12}
