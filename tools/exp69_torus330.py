"""EXP69 close-out check (13 Dec 04:43 PT): mesh and torus leaders at 300/330/380 FLOP/byte under v5.8 -> results/EXP69/torus_330_check.json."""
import json,sys
sys.path[:0]=['/Users/kamil/decode-chassis','/Users/kamil/decode-chassis/tools']
from search import evaluator as E
E.enable_spec()
L=json.load(open('/Users/kamil/decode-chassis/results/EXP69/leaders.json'))
out={}
for name in ('hbm3e_mesh','hbm3e_torus'):
    for fpb in range(300,381,10):
        d=dict(L[name],flop_per_byte=float(fpb))
        r=E.score(E.validate(d))
        out[f'{name}@{fpb}']=dict(score=r['combined_score'],error=r.get('error'))
        print(name,fpb,round(r['combined_score'],4),r.get('error'))
json.dump(out,open('/Users/kamil/decode-chassis/results/EXP69/torus_330_check.json','w'),indent=1)
