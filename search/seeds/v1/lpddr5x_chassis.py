"""Seed: an LPDDR5X chassis (many x16 channels per chip, more capacity per dollar of bandwidth than GDDR7)."""


def design():
    return {"memory": "lpddr5x", "pin_rate_gbps": 9.6, "units_per_chip": 48, "capacity_gb_per_unit": 4,
            "flop_per_byte": 250, "serdes_lanes": 8, "chips": 32}
