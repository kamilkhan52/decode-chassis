"""Custom DRAM, 1x2 split, 40 dies x 16 chips; FLOP/B tuned to the 14 kW provisioning edge."""


def design():
    return {   'capacity_gb_per_unit': 2.25,
               'chips': 16,
               'device': {   'bandwidth_per_die_gbs': 120.0,
                             'bit_density_gbit_mm2': 0.25,
                             'die_capacity_gbit': 18.0,
                             'link_rate_gts': 16,
                             'package': 'standard'},
               'flop_per_byte': 306.0,
               'logic_split': '1x2',
               'memory': 'custom_dram',
               'pin_rate_gbps': None,
               'serdes_lanes': 24,
               'units_per_chip': 40}
