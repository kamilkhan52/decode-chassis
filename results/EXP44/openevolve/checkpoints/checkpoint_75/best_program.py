"""Seed for the v5.7 search (EXP44): v5.7 local refinement best (results/EXP43/v57_refine.json); v5.7 score 0.7244."""


# EVOLVE-BLOCK-START
def design():
    # Best known: HBM4, two logic dies, 7 x 24 GB stacks, 9 chips, 3x3 torus
    # (0.9895 at fpb 156, 13.87 kW provisioned; ~0.038 kW per fpb unit).
    # fpb 158 -> ~13.95 kW: a little more FP8 for R1's compute-bound MLA.
    return {'memory': 'hbm4', 'pin_rate_gbps': 8.0, 'capacity_gb_per_unit': 24, 'units_per_chip': 7, 'serdes_lanes': 64, 'chips': 9, 'flop_per_byte': 158.0, 'fabric': 'torus2d', 'logic_dies': 2}
# EVOLVE-BLOCK-END
