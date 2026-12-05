"""Custom GDDR7-class DRAM die (0.25 Gb/mm2, 120 GB/s), UCIe-S, d2d 0.9; 24 lanes.
16 chips x 40 dies x 24 Gbit @ FLOP/B 335: 0.7287 (13.53 kW provisioned, 752 mm2).
20 x 32 x 32 Gbit: 0.6487; 28 lanes: 0 (power). Die looks edge-limited (area ~ dies^2),
so use ~0.47 kW of power margin for a little more compute: FLOP/B 340 (~+0.12 kW)."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 24, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 40, "flop_per_byte": 340, "serdes_lanes": 24, "chips": 16}
