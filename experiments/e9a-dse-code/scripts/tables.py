"""trade-off tables for REPORT.md"""
from lib import *;from summ import summary
S=summary();C={o['name']:o for o in load('codes.jsonl')};A={(o['name'],round(o['r'],4)):o for o in load('avg.jsonl')};B={(o['name'],o['r']):o for o in load('cl2.jsonl') if o['seed']==9201};W2={}
for o in load('cl2wf.jsonl'): W2.setdefault(o['name'],[]).append((o['r'],o['esc']['30'],o['frames']))
ref=None
for n in('C4','C4-orth','P15','P17','P18','P20','P22'):
    c=C[n];E=c['nb']*4;T=c['T_D4_F1'];T3=c['T_D3_F1'];cl=[B[n,r]['cap']['15']['avg'] for r in(.002,.004,.006)];u=[A[n,r]['avgit'] for r in(.002,.004,.006)]
    x=dict(cells=c['nb']/146-1,r2=S[n,'bsc']['r2']/S['C4','bsc']['r2']-1,r2s=S[n,'tlc_MSB']['r2']/S['C4','tlc_MSB']['r2']-1 if (n,'tlc_MSB') in S else 0,cl2work=[round(a*E/(b*584)-1,3) for a,b in zip(cl,[B['C4',r]['cap']['15']['avg'] for r in(.002,.004,.006)])],u8work=[round(a*E/(A['C4',r]['avgit']*584)-1,3) for a,r in zip(u,(.002,.004,.006))],cyc4=[round(a*T,1) for a in u],cyc3=[round(a*T3,1) for a in u],cl2_30_1pct=interp(W2[n],1e-2))
    print(n,{k:(round(v,4) if isinstance(v,float) else v) for k,v in x.items()},'T',T,T3)
