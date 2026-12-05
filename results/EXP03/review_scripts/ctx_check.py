import sys, json
sys.path[:0]=['/Users/kamil/decode-chassis','/Users/kamil/decode-chassis/tools']
from dataclasses import replace
import run_exp03 as R
from model.chassis import Design, build, evaluate
from model.gpu_baseline import best_at_target, fitted_params
scen,P=R.params_for('gpu_equal_overheads')
d=Design('gddr7',16,2,500,8,32); b=build(d,scen)
for eta in (None,0.724):
    Pc=replace(P,eta_attn=eta) if eta else P
    Pg=replace(fitted_params(),eta_attn=eta) if eta else fitted_params()
    for isl,osl in ((8192,1024),(7373,922)):
        ev=evaluate(b,'deepseek_v3','fp4',isl,osl,1/35,Pc,drafts=(0,1,2,3))
        g=best_at_target('b300','deepseek_v3','fp4',isl+osl/2,isl+osl,1/35,Pg,mtp=True)
        print('eta',eta,'isl/osl',isl,osl,'chassis %.0f'%ev['tok_s'],'gpu model %.0f'%(8*g['tok_s_gpu']))
# pp + draft: the reference 100 tok/s case
c=json.load(open('/Users/kamil/decode-chassis/results/EXP03/cases/deepseek_v3_fp4_100_reference.json'))['best']
print('ref100', c['pp'], c['draft'], c['ms_draft'], c['tpot_ms'], c['accept'])
