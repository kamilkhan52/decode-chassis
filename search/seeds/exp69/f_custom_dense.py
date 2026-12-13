"""Seed for the EXP69 search (v5.8 speculation objective): custom memory with a dense DDR5-class die (51.2 GB/s per die); v5.8 score 0.4475."""


# EVOLVE-BLOCK-START
def design():
    return {'memory': 'custom_dram', 'device': {'package': 'standard', 'die_capacity_gbit': 16, 'bit_density_gbit_mm2': 0.565, 'bandwidth_per_die_gbs': 51.2, 'link_rate_gts': 16}, 'units_per_chip': 64, 'chips': 20, 'flop_per_byte': 300.0, 'serdes_lanes': 24, 'logic_split': '1x2'}
# EVOLVE-BLOCK-END
