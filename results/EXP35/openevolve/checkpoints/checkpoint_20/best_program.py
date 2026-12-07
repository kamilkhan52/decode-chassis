"""G5 seed. EXP33 v5.3 best custom design (1x2 split logic, 40 DRAM dies x 16 chips, 16 GT/s): v5.3 0.6115, v5.4 0.5231, hook-corrected 0.475."""


def design():
    return {   'capacity_gb_per_unit': 2.25,
               'chips': 16,
               'device': {   'bandwidth_per_die_gbs': 120.0,
                             'bit_density_gbit_mm2': 0.25,
                             'die_capacity_gbit': 18.0,
                             'link_rate_gts': 16,
                             'package': 'standard'},
               'flop_per_byte': 305.0,
               'logic_split': '1x2',
               'memory': 'custom_dram',
               'pin_rate_gbps': None,
               'serdes_lanes': 24,
               'units_per_chip': 40}
