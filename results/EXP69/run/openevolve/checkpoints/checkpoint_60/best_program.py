"""Seed for the EXP69 search (v5.8 speculation objective): best extension-grid HBM3E design (beats the known best); v5.8 score 0.9288."""


# EVOLVE-BLOCK-START
def design():
    # 330/335/340/360 FLOP/byte all score > 0 (legal); score rises with compute (DeepSeek-R1 MTP verify
    # is compute-bound). 360 -> 0.9635 at 12.14 kW provisioned; push further to 380.
    return {'memory': 'hbm3e', 'pin_rate_gbps': 8.0, 'capacity_gb_per_unit': 24, 'units_per_chip': 8, 'serdes_lanes': 64, 'chips': 8, 'flop_per_byte': 380.0, 'fabric': 'fullmesh_groups', 'logic_dies': 2}
# EVOLVE-BLOCK-END
