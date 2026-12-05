import json
from aisim_core.sdk import ForwardPassPerfModelConfig, RustForwardPassPerfModel
pts = [(247.1, 7841, 21.15), (965.1, 7836, 30.01), (1809.3, 7841, 42.68)]
out = []
for be, ver in (("trtllm", "1.4.0rc2"), ("trtllm", "1.3.0rc29"), ("sglang", "0.5.21")):
    cfg = ForwardPassPerfModelConfig(model="nvidia/DeepSeek-R1-NVFP4", system="b300_sxm", backend=be, backend_version=ver,
                                     worker_type="decode", tp=1, attention_dp=8, moe_ep_size=8, moe_tp_size=1,
                                     estimation_mode="auto", fallback_policy="allow")
    m = RustForwardPassPerfModel.best_available(cfg)
    for B, ctx, meas in pts:
        b = max(1, round(B / 8))
        ms = float(m.static_phase_latency(batch_size=b, input_tokens=ctx - 1, output_tokens=2, prefill=False))
        out.append(dict(backend=be, version=ver, batch_total=B, per_rank=b, ctx=ctx, aisim_ms=ms, measured_ms=meas))
        print(be, ver, B, b, round(ms, 2), meas, f"{ms / meas - 1:+.1%}")
json.dump(out, open("fpm_disagg.json", "w"), indent=1)
