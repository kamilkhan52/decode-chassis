"""Custom DRAM (32 Gb dies, 0.565 Gb/mm2, UCIe-S at 1.79 Tb/s/mm), 205 GB/s per die, 197 FLOP/byte.
12 chips x 48 dies (2.3 TB, ~118 TB/s), 24 SerDes lanes: best measured layout (196 -> 1.3433, 795.2 mm2,
13.93 kW provisioned). Die is edge-bound, so FLOP/byte costs ~0 area; ~0.033 kW provisioned per FLOP/byte
-> 197 gives ~13.96 kW, under the 14 kW limit. Another lane would breach 800 mm2."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 205, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 48, "flop_per_byte": 197, "serdes_lanes": 24, "chips": 12}
