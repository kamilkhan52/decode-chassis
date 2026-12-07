"""Seed (search S1 widening, 2026-12-05 session 8): weights and DeepSeek-V3.2's index keys on GDDR7, the KV cache (or
V3.2's latent rows) on LPDDR5X. The best of a 648-point sanity grid of GDDR7 + LPDDR5X designs (0.251; the GDDR7-only
seed scores 0.429), kept as a starting point for an island, not as a result."""


def design():
    return {"memory": "gddr7", "pin_rate_gbps": 30.0, "units_per_chip": 16, "capacity_gb_per_unit": 3,
            "flop_per_byte": 250, "serdes_lanes": 8, "chips": 32,
            "second_memory": {"memory": "lpddr5x", "pin_rate_gbps": 10.7, "units_per_chip": 16, "capacity_gb_per_unit": 4},
            "placement": "latent"}
