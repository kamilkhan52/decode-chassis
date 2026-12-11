"""Seed for the v5.7 search (EXP44): v5.6 seed, still legal; v5.7 score 0.6375."""


# EVOLVE-BLOCK-START
def design():
    return {'memory': 'gddr7_fanout', 'pin_rate_gbps': 28.0, 'capacity_gb_per_unit': 3, 'units_per_chip': 32, 'serdes_lanes': 64, 'chips': 20, 'flop_per_byte': 225.0, 'fabric': 'torus2d'}
# EVOLVE-BLOCK-END
