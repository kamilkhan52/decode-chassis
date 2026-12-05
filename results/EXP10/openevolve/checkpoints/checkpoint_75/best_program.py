"""Custom DRAM (32 Gb dies, 0.565 Gb/mm2, UCIe-S at 1.79 Tb/s/mm), 205 GB/s per die, 190 FLOP/byte.
12 chips x 48 dies (576 dies = 2.3 TB, ~118 TB/s). SerDes lanes are the strongest lever
(8/16/20/22 lanes: 1.13/1.31/1.33/1.338). 22 lanes measured 784.3 mm2 and 13.63 kW provisioned;
~5.2 mm2 and ~0.045 kW per lane gives 23 lanes at ~789.5 mm2 and ~13.68 kW, inside both limits."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 205, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 48, "flop_per_byte": 190, "serdes_lanes": 23, "chips": 12}
