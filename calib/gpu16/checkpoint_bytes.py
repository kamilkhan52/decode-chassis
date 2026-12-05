"""EXP16: checkpoint bytes per model (safetensors total and the input-embedding table), read from the safetensors headers.
Usage (Cashew login node, after the env job): HF_HOME=... python checkpoint_bytes.py > checkpoint_bytes.json"""
import glob
import json
import os
import struct

from huggingface_hub import snapshot_download

out = {}
for m in ("Qwen/Qwen3-8B-FP8", "Qwen/Qwen3-30B-A3B-FP8"):
    d = snapshot_download(m, local_files_only=True)
    total = embed = 0
    for f in glob.glob(os.path.join(d, "*.safetensors")):
        with open(f, "rb") as h:
            n = struct.unpack("<Q", h.read(8))[0]
            hdr = json.loads(h.read(n))
        for k, v in hdr.items():
            if k == "__metadata__":
                continue
            b = v["data_offsets"][1] - v["data_offsets"][0]
            total += b
            if "embed_tokens" in k:
                embed += b
    out[m] = dict(total=total, embed=embed)
print(json.dumps(out, indent=1))
