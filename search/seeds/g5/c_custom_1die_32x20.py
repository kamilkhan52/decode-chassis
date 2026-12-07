"""G5 seed. EXP33 v5.3 best one-die custom design (32 DRAM dies x 20 chips, 16 GT/s): v5.3 0.5631, v5.4 0.4843, hook-corrected 0.462."""


def design():
    return {   'capacity_gb_per_unit': 2.25,
               'chips': 20,
               'device': {   'bandwidth_per_die_gbs': 120.0,
                             'bit_density_gbit_mm2': 0.25,
                             'die_capacity_gbit': 18.0,
                             'link_rate_gts': 16,
                             'package': 'standard'},
               'flop_per_byte': 300.0,
               'memory': 'custom_dram',
               'pin_rate_gbps': None,
               'serdes_lanes': 24,
               'units_per_chip': 32}
