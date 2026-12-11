"""Seed for the v5.7 search (EXP44): v5.7 local refinement best (results/EXP43/v57_refine.json); v5.7 score 0.7244."""


# EVOLVE-BLOCK-START
def design():
    # HBM4, 2 logic dies, 7x24 GB, 9 chips, 3x3 torus, 64 lanes. fpb 159 ->
    # 0.9921 at 13.99 kW prov.; 159.08 adds <= 0.004 kW (slope <= 0.05/fpb).
    return {'memory': 'hbm4', 'pin_rate_gbps': 8.0, 'capacity_gb_per_unit': 24, 'units_per_chip': 7, 'serdes_lanes': 64, 'chips': 9, 'flop_per_byte': 159.08, 'fabric': 'torus2d', 'logic_dies': 2}
# EVOLVE-BLOCK-END
