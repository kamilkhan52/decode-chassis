"""Seed for the v5.7 search (EXP44): v5.6 seed, still legal; v5.7 score 0.6375."""


# EVOLVE-BLOCK-START
def design():
    # HBM4, two logic dies, 7 x 24 GB stacks per chip, 9 chips on a 3x3 torus
    # (best known: 0.9836 at flop_per_byte 150, 13.64 kW provisioned).
    # 24 GB beats 36 GB (seller margin on capacity) and 7 stacks beat 6 (bandwidth).
    # Use the remaining provisioning headroom for ~4% more FP8 compute, aimed at
    # the partly compute-bound DeepSeek-R1 MLA attention.
    return {'memory': 'hbm4', 'pin_rate_gbps': 8.0, 'capacity_gb_per_unit': 24, 'units_per_chip': 7, 'serdes_lanes': 64, 'chips': 9, 'flop_per_byte': 156.0, 'fabric': 'torus2d', 'logic_dies': 2}
# EVOLVE-BLOCK-END
