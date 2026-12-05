"""Custom GDDR7-class DRAM die (0.25 Gb/mm2, 120 GB/s), UCIe-S, d2d 1.2, 24 lanes, 48 x 20 Gbit/chip.
13 chips @365: 0.7799 (13.67 kW prov); 14 chips @325: 0.8025 (13.64 kW prov).
Power fit: ~0.00172 kW per chip per FLOP/B + ~0.30 kW per chip + ~1.6 kW base.
15 chips @300: est. ~13.85 kW provisioned, +7% BW/capacity. Untested.
GDDR7 commodity (32 x 16 x 4 GB, FLOP/B 323) scored only 0.5591."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 20, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 1.2},
            "units_per_chip": 48, "flop_per_byte": 300, "serdes_lanes": 24, "chips": 15}
