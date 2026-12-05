"""Custom DRAM (32 Gb dies, 0.565 Gb/mm2, UCIe-S at 1.79 Tb/s/mm), 205 GB/s per die, 193 FLOP/byte.
12 chips x 48 dies (576 dies = 2.3 TB, ~118 TB/s), 24 SerDes lanes. 190/23 lanes measured 789.7 mm2,
13.68 kW provisioned (1.338). Die area is edge-bound (710 mm2 at 8 lanes for 175-190 FLOP/byte),
~5.4 mm2 and ~0.05 kW per lane -> ~795 mm2; ~0.3 kW per PFLOP/s -> +3 FLOP/byte ~ +0.1 kW, ~13.85 kW."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 205, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 48, "flop_per_byte": 193, "serdes_lanes": 24, "chips": 12}
