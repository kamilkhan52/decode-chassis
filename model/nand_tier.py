"""NAND tier for sparsely read latent KV (EXP09; search device level v2 building block).

A chip may attach NAND dies on its own ONFI/Toggle-class channels. The tier holds only the latent KV of a sparse-attention
model (DeepSeek-V3.2 DSA): every token's index key, the weights and everything else stay in DRAM. Per decode step and
layer, the indexer picks the top-k tokens and their latent rows (576 B) are read from NAND:

* reads: one page sense per selected (token, layer), assumed scattered (no two selected tokens share a page). A plane is
  busy tR per sense, so a die gives planes / tR senses/s; the channel moves only the needed bytes (random column read)
  at 0.75 x its rate plus a fixed command overhead per sense. Both limits are derated to UTIL for queueing headroom.
* latency: the selection is known only after the layer's indexer runs, so L x (tR + LDPC decode) is added to every
  step (conservative: microbatch overlap could hide part of it).
* lifetime (hard limit, LIFE_YEARS): P/E per block per second = host writes x WA / capacity + read-reclaim
  (search/nand.py: reads per block / read-disturb limit x WA / (1 + OP)) must stay below P/E endurance / lifetime. Host
  writes = each sequence's latent KV once per D decode tokens (D = tokens decoded per write of the KV; 1,024 = one
  128k/1k request without reuse).

Scenario tuples are (favourable, mid, unfavourable) to the chassis, like the chassis inputs' low/mid/high.
Sources: data/tech_envelope.yaml (flash_read_tier rows), search/nand.py, assets/prices.csv; [estimate] where marked.
"""
from __future__ import annotations

SCEN = {"low": 0, "mid": 1, "high": 2}
LIFE_YEARS = 5.0
YEAR_S = 365.25 * 24 * 3600
UTIL = 0.7                    # senses run at <= 70 % of the die and channel limits [estimate]
FILL = 0.9                    # usable share of the tier's capacity [estimate]
OP = 0.28                     # over-provisioning that shares reclaim writes (search/nand.py default)

TYPES = {
    # XL-FLASH class (Kioxia), 4 KB page, 16 planes [envelope nand_tr_low_latency_slc_us, nand_page_size_kb, planes].
    "ll_slc": dict(page=4096, tR=(3e-6, 4e-6, 5e-6), planes=16, die_gbit=128, pe=(1e5, 1e5, 1e5), rd=(1e6, 1e6, 1e6),
                   ppb=(64, 256, 1024), usd_gb=(1.0, 1.6, 3.3)),
    # Planar SLC, 4 KB page, 2 planes [envelope nand_tr_slc_planar_us].
    "slc": dict(page=4096, tR=(12e-6, 25e-6, 25e-6), planes=2, die_gbit=32, pe=(1e5, 1e5, 1e5), rd=(1e6, 1e6, 1e6),
                ppb=(64, 256, 1024), usd_gb=(0.67, 0.89, 3.3)),
    # pSLC mode on a 1 Tb 3D TLC die (one bit per cell: 341 Gb), 16 KB page, 6 planes [envelope nand_tr_pslc_us].
    "pslc": dict(page=16384, tR=(15e-6, 20e-6, 30e-6), planes=6, die_gbit=341, pe=(1e5, 5e4, 3e4),
                 rd=(5.1842e5, 1e5, 5.456e4), ppb=(1024, 2048, 3072), usd_gb=(0.45, 0.67, 1.0)),
}
CHANNEL = dict(gtps=(4.8, 3.6, 2.4), cmd_s=(0.1e-6, 0.2e-6, 0.4e-6), ecc_s=(1e-6, 2e-6, 4e-6),
               mm2=(1.0, 1.5, 2.5), shore_mm=(0.5, 0.8, 1.2),            # controller + LDPC + PHY per channel [estimate]
               attach_usd=(1, 2, 4), board_mm2_per_die=(37.5, 50, 75),    # per die: 4-die package 150/200/300 mm2 [estimate]
               wa=(1.0, 1.2, 2.0),                                        # KV written sequentially, freed per request [estimate]
               arr_pj_bit=(8.0, 20.0, 102.4), io_pj_bit=(0.87, 2.85, 3.69))  # envelope nand_array_read_energy, nand_io_energy


def tier(kind: str, channels: int, dies_per_channel: int, scen: str = "mid", d_tokens: float = 1024,
         cluster: float = 1.0) -> dict:
    """Physical description of one chip's tier, in the units the step model uses. cluster: selected rows read per page
    sense (1 = scattered, the preregistered assumption; > 1 = selected tokens share pages, a post-hoc sensitivity)."""
    t, c, i = TYPES[kind], CHANNEL, SCEN[scen]
    dies = channels * dies_per_channel
    return dict(kind=kind, channels=channels, dies=dies, cap=dies * t["die_gbit"] / 8 * 1e9, page=t["page"],
                tR=t["tR"][i], planes=t["planes"], pe=t["pe"][i], rd=t["rd"][i], ppb=t["ppb"][i],
                chan_Bps=c["gtps"][i] * 1e9 * 0.75, cmd_s=c["cmd_s"][i], ecc_s=c["ecc_s"][i], wa=c["wa"][i],
                arr_pj_bit=c["arr_pj_bit"][i], io_pj_bit=c["io_pj_bit"][i], usd_gb=t["usd_gb"][i], d_tokens=d_tokens,
                cluster=cluster)


def sense_rate(kv: dict, row_bytes: float) -> float:
    """Usable page senses per second for one chip (die limit vs channel limit, derated by UTIL). Each sense delivers
    kv['cluster'] rows of row_bytes."""
    die = kv["dies"] * kv["planes"] / kv["tR"]
    chan = kv["channels"] / (row_bytes * kv.get("cluster", 1.0) / kv["chan_Bps"] + kv["cmd_s"])
    return UTIL * min(die, chan)


def exposed_latency(kv: dict, layers: int) -> float:
    return layers * (kv["tR"] + kv["ecc_s"])


def max_seqs_lifetime(kv: dict, tier_bytes_per_seq: float, senses_per_seq_step: float, steps_per_s: float,
                      u: float) -> float:
    """Largest number of sequences (per chip) whose writes and read reclaims the tier survives for LIFE_YEARS."""
    C = kv["cap"]
    host = tier_bytes_per_seq * u / kv["d_tokens"] * kv["wa"] / C                 # P/E per block per s, per sequence
    reclaim = senses_per_seq_step * steps_per_s * kv["page"] * kv["ppb"] / C / kv["rd"] * kv["wa"] / (1 + OP)
    budget = kv["pe"] / (LIFE_YEARS * YEAR_S)
    return budget / (host + reclaim)


def cost_power_area(kv: dict, scen: str, row_bytes: float = 576.0) -> dict:
    """Per-chip adders: NAND dies and attach (USD), die area and shoreline for the channels, board area, peak power."""
    c, i = CHANNEL, SCEN[scen]
    s = sense_rate(kv, row_bytes)
    w = s * (kv["page"] * 8 * kv["arr_pj_bit"] + row_bytes * kv.get("cluster", 1.0) * 8 * kv["io_pj_bit"]) * 1e-12 + kv["dies"] * 0.05  # 0.05 W idle per die [estimate]
    return dict(usd=kv["cap"] / 1e9 * kv["usd_gb"] + kv["dies"] * c["attach_usd"][i],
                mm2=kv["channels"] * c["mm2"][i], shore_mm=kv["channels"] * c["shore_mm"][i],
                board_mm2=kv["dies"] * c["board_mm2_per_die"][i], w=w)
