import sys, json
sys.path[:0]=['/Users/kamil/decode-chassis','/Users/kamil/decode-chassis/tools']
from dataclasses import replace
import model.chassis as Ch
import run_exp03 as R
from model.chassis import as_row, build, design_space, evaluate
def search(setting,u,eta,w=None):
    Ch.INPUTS["silicon"]["fp8_w_per_tflops"]={"low":0.10,"mid":0.15,"high":0.22} if w is None else {"low":w,"mid":w,"high":w}
    scen,P=R.params_for(setting)
    if eta: P=replace(P,eta_attn=eta,mtp_alpha=0.676)
    best=None
    for d in design_space():
        b=build(d,scen)
        if not b: continue
        ev=evaluate(b,'deepseek_v3','fp4',8192,1024,1/u,P,drafts=(0,1,2,3))
        if ev:
            r=as_row(b,ev)
            if best is None or r['tok_s_per_kusd']>best['tok_s_per_kusd']: best=r
    cs=json.load(open(f'/Users/kamil/decode-chassis/results/EXP03/cases/deepseek_v3_fp4_{u}_{setting}.json'))
    print(setting,u,'eta',eta,'w',w,'ratio %.3f'%(best['tok_s_per_kusd']/cs['gpu_tok_s_per_kusd']),'thr %.2f'%(best['tok_s']/cs['gpu_tok_s']),best['chips'],best['units'],best['mem'],best['flop_per_byte'],best['lanes'],best['power_kw'],'d',best['draft'],flush=True)
for args in [('gpu_equal_overheads',35,0.724,None),('reference',35,0.724,None),('gpu_equal_overheads',35,0.724,0.23)]:
    search(*args)
