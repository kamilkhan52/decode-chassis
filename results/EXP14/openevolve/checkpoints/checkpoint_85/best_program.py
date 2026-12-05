"""Custom GDDR7-class DRAM die (0.25 Gb/mm2, 120 GB/s), UCIe-S, 24 lanes, FLOP/B 340.
16 x 40 x 24 Gbit @ d2d 0.9: 0.7300 (752 mm2, edge-limited). 40 x 32 Gbit: 0 (package area).
Fewer chips: 13 x 48 x 20 Gbit (same 3840 mm2 DRAM per package), d2d 1.2 so 48 dies need
less die edge than 40 did at 0.9."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 20, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 1.2},
            "units_per_chip": 48, "flop_per_byte": 340, "serdes_lanes": 24, "chips": 13}
