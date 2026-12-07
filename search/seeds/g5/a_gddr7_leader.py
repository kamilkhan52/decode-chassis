"""Seed for EXP14: EXP10's best GDDR7 design (0.559 under v4.1; scored identically under v3).
"""
"""Seed: an LPDDR5X chassis (many x16 channels per chip, more capacity per dollar of bandwidth than GDDR7)."""


def design():
    # GDDR7 30 Gb/s x 16 x 4 GB, 32 chips -> 61 TB/s, 2.05 TB (V3.2 128k KV fits).
    # 12 lanes is the sweet spot (8 -> 0.5311). FLOP/B lifts DeepSeek MLA at ~0.02 kW each:
    # 300 -> 0.5552, 320 -> 0.5586 (13.92 kW), 322 -> 0.5589 (13.96 kW provisioned).
    # 323 -> ~13.98 kW, still under 14 kW; 324 would sit right at the limit.
    return {"memory": "gddr7", "pin_rate_gbps": 30, "units_per_chip": 16, "capacity_gb_per_unit": 4,
            "flop_per_byte": 323, "serdes_lanes": 12, "chips": 32}
