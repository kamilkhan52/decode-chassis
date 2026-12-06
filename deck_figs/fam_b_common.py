"""Shared loaders and checks for the family-B deck figures (method + answer).

Every value is read from a result file under ~/decode-chassis/results (read-only). `close()` fails loudly when a file
value no longer matches the number INVENTORY.md quotes, so a rerun of an experiment cannot silently change a slide.
"""
import csv
import json

from style import RES

EXP06 = RES / "EXP06" / "run" / "analysis.csv"
MODEL_NAMES = {          # result-file key -> plain name used on the slides (INVENTORY §2; data/workloads.yaml)
    "deepseek_v3": "DeepSeek-R1", "kimi_k2": "Kimi K2", "qwen3_235b": "Qwen3-235B", "qwen35_397b": "Qwen3.5-397B",
    "gpt_oss_120b": "gpt-oss-120b", "llama31_70b": "Llama-3.1-70B",
}
SETTING_NAMES = {        # EXP06 setting key -> plain words (INVENTORY §9 "Settings")
    "optimistic_overheads": "Optimistic overheads", "base": "Design case", "gpu_equal_overheads": "GPU-equal overheads",
    "reference": "Reference", "sober": "Reference, 1.5× collective latency", "reference_alpha_low": "Low draft acceptance",
    "reference_alpha_high": "High draft acceptance", "as_measured_rtx_pro": "As measured on RTX PRO 6000",
}


def close(value, expected, tol, what):
    """Assert |value - expected| <= tol; fail loudly with both numbers."""
    if abs(value - expected) > tol:
        raise AssertionError(f"{what}: file gives {value!r}, INVENTORY quotes {expected!r} (tolerance {tol})")


def exp06_rows():
    rows = list(csv.DictReader(EXP06.open()))
    for r in rows:
        r["tok_s_user"] = int(r["tok_s_user"])
        for k in ("per_usd", "throughput", "symmetric_per_usd", "symmetric_throughput", "gpu_factor", "four_year",
                  "price_usd", "fabric_usd", "gpu_tok_s"):
            r[k] = float(r[k])
    return rows


def exp06(model, speed, setting):
    hits = [r for r in exp06_rows() if r["model"] == model and r["tok_s_user"] == speed and r["setting"] == setting]
    assert len(hits) == 1, (model, speed, setting, len(hits))
    return hits[0]


def exp06_case(model="deepseek_v3", speed=35, setting="gpu_equal_overheads"):
    path = RES / "EXP06" / "run" / "cases" / f"{model}_fp4_{speed}_{setting}.json"
    return json.loads(path.read_text())
