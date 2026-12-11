"""Seed for the v5.6 search: best EXP43 grid design (c_gddr7_chiplets_32)."""


# EVOLVE-BLOCK-START
def design():
    return {'memory': 'gddr7_fanout', 'pin_rate_gbps': 28.0, 'capacity_gb_per_unit': 3, 'units_per_chip': 32, 'serdes_lanes': 64, 'chips': 20, 'flop_per_byte': 225.0, 'fabric': 'torus2d'}
# EVOLVE-BLOCK-END
