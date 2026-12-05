import sys, json
sys.path[:0]=['/Users/kamil/decode-chassis','/Users/kamil/decode-chassis/tools']
from dataclasses import replace
from concurrent.futures import ProcessPoolExecutor
def job(a):
    setting,u,eta=a
    import run_exp03 as R
    from model.chassis import as_row, build, design_space, evaluate
    from model.gpu_baseline import drafts_for
    scen,P=R.params_for(setting)
    if eta: P=replace(P,eta_attn=eta)
    best=None
    for d in design_space():
        b=build(d,scen)
        if not b: continue
        ev=evaluate(b,'deepseek_v3','fp4',8192,1024,1/u,P,drafts=drafts_for('deepseek_v3',True))
        if ev:
            r=as_row(b,ev)
            if best is None or r['tok_s_per_kusd']>best['tok_s_per_kusd']: best=r
    gpu={20:None}
    return setting,u,eta,best
if __name__=='__main__':
    jobs=[(s,int(sys.argv[1]),float(sys.argv[2]) if len(sys.argv)>2 else None) for s in ('gpu_equal_overheads','reference','optimistic_overheads','base')]
    with ProcessPoolExecutor(4) as ex:
        for s,u,eta,b in ex.map(job,jobs):
            cs=json.load(open(f'/Users/kamil/decode-chassis/results/EXP03/cases/deepseek_v3_fp4_{u}_{s}.json'))
            print(s,u,eta,'ratio %.3f'%(b['tok_s_per_kusd']/cs['gpu_tok_s_per_kusd']),'thr %.2f'%(b['tok_s']/cs['gpu_tok_s']),b['chips'],b['units'],b['mem'],b['flop_per_byte'],b['lanes'],'d',b['draft'],'ms',{k:b[k] for k in b if k.startswith('ms_')},flush=True)
            json.dump(b,open(f'/tmp/exp03rev/best_{s}_{u}_{eta}.json','w'))
