"""Custom DRAM (32 Gb, 0.565 Gb/mm2, UCIe-S 1.79), 35 dies x 286.2 GB/s, 20 lanes.
Chips/F/B: 12/196 1.3791, 13/165 1.3885 (13.78 kW prov), 13/169 1.3920 (13.93 kW prov,
799.5 mm2), 14/145 1.3824. ~0.0375 kW prov per F/B at 13 chips, so 170 -> ~13.97 kW
(171 would exceed 14). Trying 13/170, unverified. Fallback: 13/169."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 286.2, "d2d_tbps_per_mm": 1.79},
            "units_per_chip": 35, "flop_per_byte": 170, "serdes_lanes": 20, "chips": 13}
