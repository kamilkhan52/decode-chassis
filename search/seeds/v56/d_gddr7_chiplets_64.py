"""Seed for the v5.6 search: best EXP43 grid design (d_gddr7_chiplets_64)."""


# EVOLVE-BLOCK-START
def design():
    return {'memory': 'gddr7_fanout', 'pin_rate_gbps': 28.0, 'capacity_gb_per_unit': 3, 'units_per_chip': 64, 'serdes_lanes': 64, 'chips': 9, 'flop_per_byte': 300.0, 'logic_dies': 2, 'fabric': 'torus2d'}
# EVOLVE-BLOCK-END
