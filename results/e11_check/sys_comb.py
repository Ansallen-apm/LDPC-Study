# E11 routed inputs + E12 CL2 table, on E9b's system model
import sys,json,copy,csv
R='/home/user/ldpc-study/experiments/';B='/tmp/claude-0/s/274633766428/scratchpad/'
sys.path.insert(0,R+'e9b-dse-hw/scripts');sys.argv=['x',B+'e9b','/tmp'];import system9 as S
base=copy.deepcopy(S.J)
rd=lambda f:[{k:int(v) for k,v in x.items()} for x in csv.DictReader(open(f))]
C=json.load(open(R+'e11-pnr/results/cases.json'))
def put(c,x):
    o=S.J[c]=copy.deepcopy(base[c]);v=o['var']['nominal'];r4=dict(v['0.004']);
    for r in v:
        for k in('iter','load'):
            if k in v[r]: v[r][k]*=x[k]/r4[k]
    o['area_um2']=x['area_um2'];o['time']['x1']['fmax_mhz']=x['fmax']
for case in('E9c','routed_all_paths','routed_data_paths'):
    S.J.update(copy.deepcopy(base))
    if case!='E9c': put('p4f4',C[case]['ms_in']);put('bp8',C[case]['bf_in'])
    for t in('old','new'):
        for r in('0.002','0.004','0.006','0.007','0.008'):
            S.S.clear();S.S[f'P20_pc8_{r}']=rd(f'{B}e12/stats/{t}_{r}.csv');S.S[f'P20_pc4_{r}']=rd(f'{B}e12/stats/ms_{r}.csv')
            for N in(1,6):
                try: m=S.ms_eng('p4f4','x1');b=S.bf_eng('bp8','x1');
                except Exception as e: print(e);continue
                try:x=S.A(m,b,N,r)
                except KeyError as e: print(case,t,r,'KeyError',e);continue
                print(f"{case:18s} {t} p4f4+{N}xbp8 {r} {x['gbs']:.1f} GB/s {x['pj']:.3f} pJ/bit area {x['area']/1e6:.2f} util {x['util']:.2f} esc {x['esc']:.4f} lat {x['lat']:.0f}")
