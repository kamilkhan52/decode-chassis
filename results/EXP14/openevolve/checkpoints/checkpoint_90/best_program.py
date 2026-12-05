"""Custom GDDR7-class DRAM die (0.25 Gb/mm2, 120 GB/s), UCIe-S, 24 lanes.
20 x 32 x 32 Gbit @ d2d 0.9, FLOP/B 335: 0.6487 (13.98 kW provisioned).
13 x 48 x 20 Gbit @ d2d 1.2, FLOP/B 340: 0.7797 (13.11 kW provisioned, 637 mm2 edge-limited).
Spend the ~0.9 kW headroom on compute (~0.023 kW per FLOP/B unit): FLOP/B 365 -> ~13.7 kW.
Edge-limited die should absorb the extra FP8 units at little area cost; helps MLA attention."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 20, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 1.2},
            "units_per_chip": 48, "flop_per_byte": 365, "serdes_lanes": 24, "chips": 13}
