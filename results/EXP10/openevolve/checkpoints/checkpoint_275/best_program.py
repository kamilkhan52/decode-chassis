"""Custom DRAM 32 Gb, UCIe-S 1.79. 12 chips x 35 dies, 286.2 GB/s/die, 20 lanes, 196 F/B:
1.3791 (799.5 mm2, 13.95 kW prov, both at limit). 48x205/24 lanes: 1.3433.
Best known: 12 x 34 dies x 294.6, 20 lanes, 196 F/B: 1.3792.
Probe: die is edge-bound, so lower F/B saves power (not area); spend it on a 13th chip.
Trying 13 chips, F/B 165. Fallback: 12 x 34 x 294.6 / 196."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 286.2, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 165, "serdes_lanes": 20, "chips": 13}
