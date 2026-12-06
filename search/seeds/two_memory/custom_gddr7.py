"""Seed (search S1 widening, 2026-12-05 session 8): weights on the custom DRAM die (UCIe-S, as the custom-die seed),
the KV cache on GDDR7. The best of a 320-point random probe of mixed designs (0.289), kept as a starting point for an
island, not as a result.
v4 (session 9): the custom die now has a GDDR7-class datapath (0.25 Gb/mm2, 120 GB/s; column-path limit); v3 in
seeds/v3/.v5 (EXP29, 2026-12-06): the link is declared as a rate (whole UCIe-S modules, derived edge); the v4.2 version
is in seeds/v42/.
"""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "link_rate_gts": 16},
            "units_per_chip": 16, "flop_per_byte": 150, "serdes_lanes": 8, "chips": 16,
            "second_memory": {"memory": "gddr7", "pin_rate_gbps": 30.0, "units_per_chip": 4, "capacity_gb_per_unit": 4},
            "placement": "latent"}
