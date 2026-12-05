"""Custom DRAM (32 Gb dies at 0.565 Gb/mm2, UCIe-S on organic substrate, 256 GB/s per die), 16 dies per chip,
200 FLOP/byte; 26 chips for more KV capacity (V3.2-128k) within the power-provisioning rule."""


def design():
    return {"memory": "custom_dram",
            "device": {"package": "standard", "die_capacity_gbit": 32, "bit_density_gbit_mm2": 0.565,
                       "bandwidth_per_die_gbs": 256, "d2d_tbps_per_mm": 0.9},
            "units_per_chip": 16, "flop_per_byte": 200, "serdes_lanes": 8, "chips": 26}
