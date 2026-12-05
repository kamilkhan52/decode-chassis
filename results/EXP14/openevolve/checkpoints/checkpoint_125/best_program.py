"""Custom GDDR7-class die (0.25 Gb/mm2, 120 GB/s), UCIe-S, d2d 1.2, 24 lanes, 48 x 20 Gbit/chip.
13 chips @ FLOP/B 365: 0.7799; 15 chips @ 304: 0.8037 (more chips, less FLOP/B helps).
Power fit: prov ~ chips*(0.332 + 0.00197*FLOP/B) kW -> 16 chips @ 274 ~ 13.98 kW.
32 dies x 20 chips @ d2d 0.9 family plateaued at 0.649."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 20, "bit_density_gbit_mm2": 0.25,
                       "bandwidth_per_die_gbs": 120.0, "d2d_tbps_per_mm": 1.2},
            "units_per_chip": 48, "flop_per_byte": 274, "serdes_lanes": 24, "chips": 16}
