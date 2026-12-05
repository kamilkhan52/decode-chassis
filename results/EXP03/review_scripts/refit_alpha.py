import sys, math
sys.path[:0]=['/Users/kamil/decode-chassis','/Users/kamil/decode-chassis/tools']
from dataclasses import replace
import numpy as np
from scipy.optimize import minimize_scalar
import calibrate_gpu as C
from model.gpu_baseline import fitted_params
from model.gpu_step import step_time
P0=replace(fitted_params(),eta_attn=0.724)
mtp=C.load_points('mtp')
def sel(hw): return [r for r in mtp if r['hw']==hw and r['model']=='deepseek_v3' and r['prec']=='fp4' and r['disagg']]
def pred(r,P): return min(step_time(r['hw'],'deepseek_v3','fp4',r['tp'],r['ep'],r['dpattn'],r['batch'],r['ctx'],P,draft=d).tpot for d in (1,2,3))
for hw in ('b300','gb300','gb200','b200'):
    rows=sel(hw)
    f=minimize_scalar(lambda a: sum(math.log(pred(r,replace(P0,mtp_alpha=a))/r['tpot'])**2 for r in rows),bounds=(0.05,0.98),method='bounded')
    Pb=replace(P0,mtp_alpha=0.7083)
    e=[abs(pred(r,replace(P0,mtp_alpha=f.x))/r['tpot']-1) for r in rows]
    print(hw,'alpha %.3f'%f.x,'median|err| %.3f'%np.median(e), 'n',len(rows))
