"""Custom DRAM 32 Gb, UCIe-S 1.79, 35 dies x 286.2 GB/s, 20 lanes.
12 chips/196 F/B: 1.3791 (13.95 kW prov). 13 chips/165 F/B: 1.3885 (13.78 kW prov, 799.5 mm2).
Die is edge-bound, so F/B costs power only (~0.04 kW prov per F/B at 13 chips, estimated).
Trying 13 chips/169 F/B to spend the headroom on DeepSeek-V3 compute. Fallback: 165."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 286.2, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 169, "serdes_lanes": 20, "chips": 13}
