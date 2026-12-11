"""Seed for the v5.7 search (EXP44): v5.6 seed, still legal; v5.7 score 0.6375."""


# EVOLVE-BLOCK-START
def design():
    # HBM4, 2 logic dies, 7 x 24 GB stacks, 9 chips, 3x3 torus, 64 lanes.
    # fpb 150/156/158 -> 0.9836/0.9895/0.9912 at 13.64/13.87/13.95 kW
    # provisioned (~0.04 kW per fpb); 159 should land at ~13.99 kW.
    return {'memory': 'hbm4', 'pin_rate_gbps': 8.0, 'capacity_gb_per_unit': 24, 'units_per_chip': 7, 'serdes_lanes': 64, 'chips': 9, 'flop_per_byte': 159.0, 'fabric': 'torus2d', 'logic_dies': 2}
# EVOLVE-BLOCK-END
