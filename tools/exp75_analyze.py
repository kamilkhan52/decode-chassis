"""EXP75: attained decode bandwidth from llama-batched-bench runs (run on Cashew with exp75/venv, which has the gguf package).

Step time = T_TG / TG (each of B sequences generates TG tokens in TG steps). Bytes per step:
  dense: every weight tensor except token_embd (decode reads one embedding row), plus the KV read at the mean context;
  MoE: every non-expert tensor + per layer the expected number of distinct experts touched by B tokens with top-k routing,
       E * (1 - (1 - k/E)^B) (uniform routing; real routing is skewed, so this overstates distinct experts slightly at B > 1),
       times the bytes of one expert (gate + up + down); plus KV.
KV per token per layer = 2 * n_kv_heads * head_dim * 2 bytes (f16 cache); mean context during TG = npp + ntg / 2.
Usage: venv/bin/python exp75_analyze.py out_<jobid>   ->  out_<jobid>/summary.json
"""
import glob
import json
import os
import re
import sys

from gguf import GGUFReader

E = os.path.dirname(os.path.abspath(__file__))


def model_bytes(path):
    r = GGUFReader(path)
    f = {k: r.fields[k] for k in r.fields}

    def val(key):
        for k in f:
            if k.endswith(key):
                p = f[k]
                return p.parts[p.data[0]][0] if p.data else None
        return None
    tot, embd, expert, nonexp = 0, 0, 0, 0
    for t in r.tensors:
        n = int(t.n_bytes)
        tot += n
        if t.name.startswith("token_embd"):
            embd += n
        elif "_exps" in t.name:
            expert += n
        else:
            nonexp += n
    meta = dict(n_layer=int(val(".block_count")), n_head_kv=int(val(".attention.head_count_kv")),
                head_dim=int(val(".attention.key_length") or 0) or None,
                n_expert=int(val(".expert_count") or 0), k_expert=int(val(".expert_used_count") or 0))
    if not meta["head_dim"]:
        meta["head_dim"] = int(val(".embedding_length")) // int(val(".attention.head_count"))
    return dict(total=tot, token_embd=embd, experts=expert, non_expert_ex_embd=nonexp, **meta)


def parse(txt):
    rows = []
    for line in open(txt):
        if not line.startswith("|") or "PP" in line or "---" in line:
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        try:
            pp, tg, b, nkv, tpp, spp, ttg, stg, t, s = c[:10]
            rows.append(dict(pp=int(pp), tg=int(tg), b=int(b), t_tg=float(ttg), s_tg=float(stg)))
        except ValueError:
            continue
    return rows


def main(out):
    models = {"dense": "Qwen3-8B-Q8_0.gguf", "moe": "Qwen3-30B-A3B-Q8_0.gguf"}
    mb = {k: model_bytes(os.path.join(E, "models", v)) for k, v in models.items()}
    bw = {}
    for f in ("membw_socket0.jsonl", "membw_node.jsonl"):
        p = os.path.join(out, f)
        if os.path.exists(p):
            L = [json.loads(x) for x in open(p) if x.strip()]
            bw[f.split(".")[0]] = dict(read_GBps=max(x["read_GBps"] for x in L), triad_GBps=max(x["triad_GBps"] for x in L),
                                       runs=L)
    res = dict(model_bytes=mb, stream=bw, runs={})
    for txt in sorted(glob.glob(os.path.join(out, "*_r[0-9].txt"))):
        name = os.path.basename(txt)[:-4]
        kind = name.split("_")[0]
        m = mb[kind]
        rows = []
        for r in parse(txt):
            step = r["t_tg"] / r["tg"]
            ctx = r["pp"] + r["tg"] / 2
            kv = 2 * m["n_head_kv"] * m["head_dim"] * 2 * m["n_layer"] * ctx * r["b"]
            if kind == "moe" and m["n_expert"]:
                per_expert = m["experts"] / (m["n_layer"] * m["n_expert"])
                distinct = m["n_expert"] * (1 - (1 - m["k_expert"] / m["n_expert"]) ** r["b"])
                w = m["non_expert_ex_embd"] + m["n_layer"] * distinct * per_expert
            else:
                w = m["non_expert_ex_embd"] + m["experts"]
            rows.append(dict(**r, step_s=step, weight_bytes=w, kv_bytes=kv, attained_GBps=(w + kv) / step / 1e9,
                             weight_GBps=w / step / 1e9))
        res["runs"][name] = rows
    json.dump(res, open(os.path.join(out, "summary.json"), "w"), indent=1)
    for name, rows in res["runs"].items():
        print(name, [(r["b"], round(r["attained_GBps"], 1), round(r["s_tg"], 1)) for r in rows])
    print({k: (v["read_GBps"], v["triad_GBps"]) for k, v in bw.items()})


if __name__ == "__main__":
    main(sys.argv[1])
