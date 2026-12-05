import sys, math
sys.path[:0]=['/Users/kamil/decode-chassis','/Users/kamil/decode-chassis/tools']
from dataclasses import replace
import numpy as np
from scipy.optimize import minimize_scalar
import calibrate_gpu as C
from model.gpu_baseline import fitted_params, best_at_target
from model.gpu_step import step_time
P0=fitted_params()
pts=[r for r in C.load_points('none')+C.load_points('mtp') if r['hw']=='b300' and r['model']=='deepseek_v3' and r['prec']=='fp4' and r['disagg'] and r['isl']==8192]
def pred(r,P):
    ds=(1,2,3) if r['spec']=='mtp' else (0,)
    return min(step_time('b300','deepseek_v3','fp4',r['tp'],r['ep'],r['dpattn'],r['batch'],r['ctx'],P,draft=d).tpot for d in ds)
for r in pts:
    print(r['spec'],r['tp'],r['dpattn'],round(r['batch']),'meas %.1f pred %.1f'%(r['tpot']*1e3,pred(r,P0)*1e3))
for name in ['eta_attn','eta_link']:
    def loss(x):
        P=replace(P0,**{name:x}); return sum(math.log(pred(r,P)/r['tpot'])**2 for r in pts)
    f=minimize_scalar(loss,bounds=(0.05,1.0),method='bounded')
    P=replace(P0,**{name:f.x})
    errs=[pred(r,P)/r['tpot']-1 for r in pts]
    m=best_at_target('b300','deepseek_v3','fp4',8704,9216,1/35,P,mtp=True)
    print(name, 'fit %.3f'%f.x, 'median|err| %.3f'%np.median(np.abs(errs)), 'model B300 @35 = %.0f tok/s/server'%(8*m['tok_s_gpu']), 'd',m['draft'])
m=best_at_target('b300','deepseek_v3','fp4',8704,9216,1/35,P0,mtp=True); print('base', 8*m['tok_s_gpu'])
