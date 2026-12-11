"""Seed for the v5.6 search: best EXP43 grid design (a_hbm3e)."""


# EVOLVE-BLOCK-START
def design():
    return {'memory': 'hbm3e', 'pin_rate_gbps': 8.0, 'capacity_gb_per_unit': 24, 'units_per_chip': 8, 'serdes_lanes': 64, 'chips': 12, 'flop_per_byte': 250.0, 'fabric': 'torus2d'}
# EVOLVE-BLOCK-END
