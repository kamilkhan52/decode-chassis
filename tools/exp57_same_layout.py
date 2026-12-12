"""EXP57 review fix: Qwen3.5 GB300 FP4 measured / model factor at 50 tok/s per layout (best, TP8 EP8, TP16 EP16 = the measured
layout), alpha 0.5 / 0.6 / 0.7. Output results/EXP57/same_layout_factors.json. Run: python3 -B tools/exp57_same_layout.py"""
import json, sys
from dataclasses import replace
sys.path[:0]=['/Users/kamil/decode-chassis','/Users/kamil/decode-chassis/tools']
import calibrate_gpu as C, model.gpu_baseline as GB
from exp55_qwen_factor import frontier
from run_exp02 import interp_frontier, ISL, OSL
GB.MTP_MODELS=set(GB.MTP_MODELS)|{"qwen35_397b"}
pts=C.load_points("none")+C.load_points("mtp")
fr,_=frontier(pts,"gb300","qwen35_397b","fp4")
NEW=GB.layouts
out={}
for name,keep in (("best",None),("tp8ep8",(8,8)),("tp16ep16",(16,16))):
    GB.layouts=(lambda hw,mk,keep=keep:[l for l in NEW(hw,mk) if keep is None or (l[0],l[1])==keep])
    for al in (0.5,0.6,0.7):
        P=replace(GB.fitted_params(),mtp_alpha=al)
        m=GB.best_at_target("gb300","qwen35_397b","fp4",ISL+OSL/2,ISL+OSL,1/50,P,mtp=True)
        meas=interp_frontier(fr,50,strict=True); mod=8*m["tok_s_gpu"]
        out[f"{name}|a{al}"]=dict(measured=meas,model=mod,factor=meas/mod,layout=f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} a={m['attn_tp']} d={m['draft']}")
        print(name,al,round(meas),round(mod),round(meas/mod,4),out[f"{name}|a{al}"]["layout"])
GB.layouts=NEW
json.dump(out,open('/Users/kamil/decode-chassis/results/EXP57/same_layout_factors.json','w'),indent=1)
