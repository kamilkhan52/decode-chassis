"""EXP16: break down checkpoint tensor payloads by use and storage dtype.

Usage on Cashew with the measurement environment active:
    HF_HOME=... python checkpoint_bytes.py > checkpoint_breakdown.json
"""
from collections import Counter, defaultdict
import glob
import json
import os
import struct

from huggingface_hub import snapshot_download

out = {}
for m in ("Qwen/Qwen3-8B-FP8", "Qwen/Qwen3-30B-A3B-FP8"):
    d = snapshot_download(m, local_files_only=True)
    tensors = defaultdict(Counter)
    for f in glob.glob(os.path.join(d, "*.safetensors")):
        with open(f, "rb") as h:
            n = struct.unpack("<Q", h.read(8))[0]
            hdr = json.loads(h.read(n))
        for k, v in hdr.items():
            if k == "__metadata__":
                continue
            if k == "model.embed_tokens.weight":
                group = "embedding"
            elif ".experts." in k:
                group = "routed_experts"
            else:
                group = "other"
            tensors[group][v["dtype"]] += v["data_offsets"][1] - v["data_offsets"][0]
    out[m] = dict(revision=os.path.basename(d), tensors=tensors)
print(json.dumps(out, indent=1))
