import json, sys
from aisim_core.sdk import ForwardPassPerfModelConfig, RustForwardPassPerfModel
out = []
cases = [("nvidia/DeepSeek-V3.2-NVFP4", "trtllm", "1.4.0rc2", 131072 + 512),
         ("nvidia/DeepSeek-V3.2-NVFP4", "vllm", "0.32.0", 131072 + 512),
         ("nvidia/DeepSeek-R1-NVFP4", "trtllm", "1.4.0rc2", 8192 + 512),
         ("nvidia/DeepSeek-R1-NVFP4", "sglang", "0.5.21", 8192 + 512)]
for model, be, ver, s in cases:
    try:
        cfg = ForwardPassPerfModelConfig(model=model, system="b300_sxm", backend=be, backend_version=ver,
                                         worker_type="decode", tp=1, attention_dp=8, moe_ep_size=8, moe_tp_size=1,
                                         estimation_mode="auto", fallback_policy="allow")
        m = RustForwardPassPerfModel.best_available(cfg)
    except Exception as e:
        print(model, be, ver, "config failed:", str(e)[:300]); continue
    for B in (8, 16, 32, 64, 128, 192, 256, 384, 512):
        try:
            t = m.static_phase_latency(batch_size=B, input_tokens=s - 1, output_tokens=2, prefill=False)
        except Exception as e:
            print(model, be, B, "failed:", str(e)[:200]); continue
        ms = float(t if isinstance(t, (int, float)) else getattr(t, "latency_ms", t))
        out.append(dict(model=model, backend=be, version=ver, ctx=s, batch=B, step_ms=ms))
        print(model, be, ver, s, B, round(ms, 2), "tok/s/server", round(B / ms * 1e3))
json.dump(out, open("fpm_sweep.json", "w"), indent=1)
