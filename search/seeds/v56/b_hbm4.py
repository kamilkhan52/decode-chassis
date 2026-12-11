"""Seed for the v5.6 search: best EXP43 grid design (b_hbm4)."""


# EVOLVE-BLOCK-START
def design():
    return {'memory': 'hbm4', 'pin_rate_gbps': 8.0, 'capacity_gb_per_unit': 24, 'units_per_chip': 6, 'serdes_lanes': 64, 'chips': 9, 'flop_per_byte': 175.0, 'fabric': 'torus2d'}
# EVOLVE-BLOCK-END
