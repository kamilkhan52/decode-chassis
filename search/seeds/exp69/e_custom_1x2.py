"""Seed for the EXP69 search (v5.8 speculation objective): custom memory, 1x2 split logic, 40 dies x 16 chips (EXP33 leader); v5.8 score 0.453."""


# EVOLVE-BLOCK-START
def design():
    return {'capacity_gb_per_unit': 2.25, 'chips': 16, 'device': {'bandwidth_per_die_gbs': 120.0, 'bit_density_gbit_mm2': 0.25, 'die_capacity_gbit': 18.0, 'link_rate_gts': 16, 'package': 'standard'}, 'flop_per_byte': 300.0, 'logic_split': '1x2', 'memory': 'custom_dram', 'pin_rate_gbps': None, 'serdes_lanes': 24, 'units_per_chip': 40}
# EVOLVE-BLOCK-END
