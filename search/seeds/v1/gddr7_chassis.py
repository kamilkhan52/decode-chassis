"""Seed: EXP03's best DeepSeek-R1 design at GPU-equal overheads (32 chips x 16 GDDR7 devices of 2 GB, 500 FLOP per
byte, 8 lanes), at 30 Gb/s. (EXP03's fixed 48-chip design draws 14.7 kW with the v3 compute energy, over the 14 kW cap.)"""


def design():
    return {"memory": "gddr7", "pin_rate_gbps": 30.0, "units_per_chip": 16, "capacity_gb_per_unit": 2,
            "flop_per_byte": 500, "serdes_lanes": 8, "chips": 32}
