"""Seed for the v5.7 search (EXP44): v5.7 local refinement best (results/EXP43/v57_refine.json); v5.7 score 0.909."""


# EVOLVE-BLOCK-START
def design():
    return {'memory': 'hbm3e', 'pin_rate_gbps': 8.0, 'capacity_gb_per_unit': 24, 'units_per_chip': 8, 'serdes_lanes': 64, 'chips': 9, 'flop_per_byte': 300.0, 'fabric': 'torus2d', 'logic_dies': 2}
# EVOLVE-BLOCK-END
