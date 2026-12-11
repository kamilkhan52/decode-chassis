"""Seed for the v5.7 search (EXP44): v5.7 local refinement best (results/EXP43/v57_refine.json); v5.7 score 0.7244."""


# EVOLVE-BLOCK-START
def design():
    return {'memory': 'gddr7_fanout', 'pin_rate_gbps': 28.0, 'capacity_gb_per_unit': 3, 'units_per_chip': 64, 'serdes_lanes': 64, 'chips': 9, 'flop_per_byte': 300.0, 'fabric': 'torus2d', 'logic_dies': 2}
# EVOLVE-BLOCK-END
