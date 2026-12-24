"""raw/runs.jsonl -> results.csv, raw/tables.md. MEASURED: iterations, failures, fallback iterations. MODELLED: bits, ops, cycles, Gb/s."""
import json,csv,math
from scipy.stats import beta
N,M,K,E,NB,MB=37376,4096,33280,149760,146,16
def cp(k,n): return (0 if k==0 else beta.ppf(.025,k,n-k+1)),(1 if k==n else beta.ppf(.975,k+1,n-k))
# ---- cost model per iteration, bits per frame ----
def ms(bc,ba): return dict(mem=2*E*ba+2*(M*(2*(bc-1)+6)+E),ops=E*(2*ba+2*(bc-1)+2),store=N*ba+M*(2*(bc-1)+6)+E)
BFc=lambda st,ch:dict(mem=2*st*N+ch*N+2*E,ops=2*E+6*N,store=(st+ch)*N+M)
COST={'NMS':ms(4,6),'MS3':ms(3,5),'MS2':ms(2,5),'MS1':ms(1,5),'CL2':BFc(2,0),'CL2S':BFc(2,0),'CL1':BFc(1,1),'FL2':BFc(2,1),'FL1':BFc(1,1),'PGDBF':BFc(1,1),'PGDBFS':BFc(1,2),'CL2i':BFc(2,0),'CL2p9':BFc(2,0),'clbf':BFc(1,1)}
CYC={'NMS':16,'MS3':16,'MS2':16,'MS1':16,'CL2p9':17+2,'CL2i':146,'clbf':146} # default 39 = ceil(146/4)+2 for Pc=4
cyc=lambda d:CYC.get(d,37 if d in('FL1','FL2','PGDBF','PGDBFS') else 39)
R=[json.loads(l) for l in open('raw/runs.jsonl')]
def capstat(r,cap):
    J=r['joint'];n=r['frames'];mx=len(r['hist'])   # tier1 index mx => failed at max iterations
    it=sum(min(a,cap)*c for a,b,c in J)/n;esc=[(b,c) for a,b,c in J if a>cap or a==mx];p=sum(c for _,c in esc)
    fi=sum(min(b,20)*c for b,c in esc)/n;sysf=sum(c for b,c in esc if b==21);return it,p,fi,sysf
def msavg(r): n=r['frames'];return sum(min(b,20)*c for a,b,c in r['joint'])/n
out=[];F=['grp','dec','chan','code','rber','cap','frames','fail','fail_rate','ci_lo','ci_hi','undetected','avg_it','p999_it','avg_col_groups','avg_layers','nms_avg_it_same_noise','fallback_ms_it_per_frame','system_fail','mem_bits_per_info_bit','ops_per_info_bit','store_bits','cycles_per_it','rho_even','rho_half']
def p999(h,n):
    a=0
    for i,x in enumerate(h):
        a+=x
        if a>=.999*n:return i
for r in R:
    d=r['dec'];n=r['frames'];c=COST[d];caps=[len(r['hist'])-1]+([12,20] if 'joint' in r and d in('CL2','CL1','CL2S') else [])+([20] if 'joint' in r and d=='PGDBF' else [])
    for cap in caps:
        if 'joint' in r: it,p,fi,sf=capstat(r,cap);p=max(p,r['ferr']) if cap==caps[0] else p;im=msavg(r);rho=((im-fi)/it,(im/2-fi)/it)
        else: it,p,fi,sf,im,rho=r['avgit'],r['ferr'],'','','',('','')
        lo,hi=cp(p,n);q=p999(r['hist'],n);out.append(dict(zip(F,[r['grp'],d,r['chan'],r['code'],r['r'],cap,n,p,p/n,lo,hi,r['undetected'],it,min(cap,q) if q else cap,r['avggrp'] or '',r['avglay'] or '',im,fi,sf,it*c['mem']/K,it*c['ops']/K,c['store'],cyc(d),*rho])))
def fmt(v): return f'{v:.5g}' if isinstance(v,float) else v
w=csv.DictWriter(open('results.csv','w'),F);w.writeheader();[w.writerow({k:fmt(v) for k,v in o.items()}) for o in out]
T=[];P=T.append
def pool(d,rb,cap,pred=lambda o:True):
    s=[o for o in out if o['dec']==d and abs(o['rber']-rb)<1e-9 and o['cap']==cap and pred(o)]
    n=sum(o['frames'] for o in s)
    if not n: return None
    g=lambda k:sum(o[k]*o['frames'] for o in s)/n
    f=sum(o['fail'] for o in s);return dict(n=n,fail=f,ci=cp(f,n),it=g('avg_it'),p=max(o['p999_it'] for o in s),im=g('nms_avg_it_same_noise') if s[0]['nms_avg_it_same_noise']!='' else None,fi=g('fallback_ms_it_per_frame') if s[0]['fallback_ms_it_per_frame']!='' else None,sf=sum(o['system_fail'] or 0 for o in s),mem=g('mem_bits_per_info_bit'),ops=g('ops_per_info_bit'),rng=(min(o['avg_it'] for o in s),max(o['avg_it'] for o in s)))
main=lambda o:o['grp']=='main'
RB=(.002,.003,.004,.005,.006,.007,.0075)
P('### T1 平均迭代（八個通道合併；CI 為合併 95% Clopper-Pearson）\n');P('| dec | RBER | frames | 失敗 | 失敗率 [95% CI] | 平均 it（通道間範圍） | p99.9（最差通道） | mem bits/info bit | ops/info bit |');P('|---|---|---|---|---|---|---|---|---|')
NM={}
for d,cap in(('PGDBF',100),('FL1',30),('FL2',30),('CL1',30),('CL2',30),('CL2',12),('MS2',20),('MS3',20)):
    for rb in RB:
        q=pool(d,rb,cap,main)
        if q:P(f"| {d} cap{cap} | {rb*100:.2f}% | {q['n']} | {q['fail']} | {q['fail']/q['n']:.2e} [{q['ci'][0]:.1e}, {q['ci'][1]:.1e}] | {q['it']:.2f} ({q['rng'][0]:.2f}–{q['rng'][1]:.2f}) | {q['p']} | {q['mem']:.0f} | {q['ops']:.0f} |")
P('')
P('NMS（與 CL2 同一批雜訊）：');P('| RBER | frames | 失敗 | 平均 it | mem/info | ops/info |');P('|---|---|---|---|---|---|')
for rb in RB:
    s=[r for r in R if r['grp']=='main' and r['dec']=='CL2' and abs(r['r']-rb)<1e-9];n=sum(r['frames'] for r in s)
    if n:f=sum(c for r in s for a,b,c in r['joint'] if b==21);im=sum(msavg(r)*r['frames'] for r in s)/n;NM[rb]=(n,f,im);P(f"| {rb*100:.2f}% | {n} | {f} | {im:.2f} | {im*COST['NMS']['mem']/K:.0f} | {im*COST['NMS']['ops']/K:.0f} |")
P('\n### T2 架構 A (tier-1 cap) 對 B：損益兩平能量比 rho = e(BF iter)/e(MS iter)\n')
P('| tier-1 | RBER | 升級率 p | BF it | fallback MS it/frame | B: MS it | rho (E_A=E_B) | rho (E_A=E_B/2) | E_A/E_B @proxy(mem) | @proxy(ops) | rho=.1 | .2 | .3 | .5 | A/B 系統失敗 |');P('|'+'---|'*15)
for d in('CL2','CL1','PGDBF'):
    for cap in((12,20) if d!='PGDBF' else (20,)):
        for rb in RB:
            q=pool(d,rb,cap,main)
            if not q:continue
            rm=COST[d]['mem']/COST['NMS']['mem'];ro=COST[d]['ops']/COST['NMS']['ops'];e=lambda x:(q['it']*x+q['fi'])/q['im']
            P(f"| {d} cap{cap} | {rb*100:.2f}% | {q['fail']/q['n']:.2e} | {q['it']:.2f} | {q['fi']:.3f} | {q['im']:.2f} | {(q['im']-q['fi'])/q['it']:.2f} | {(q['im']/2-q['fi'])/q['it']:.2f} | {e(rm):.2f} | {e(ro):.2f} | {e(.1):.2f} | {e(.2):.2f} | {e(.3):.2f} | {e(.5):.2f} | {q['sf']}/{q['n']} |")
P('\nproxy rho: '+', '.join(f"{d}: mem {COST[d]['mem']/COST['NMS']['mem']:.3f} ops {COST[d]['ops']/COST['NMS']['ops']:.3f}" for d in('CL2','CL1','FL2','PGDBF','MS3','MS2')))
P('storage bits: '+', '.join(f"{d} {COST[d]['store']}" for d in('CL2','CL1','FL2','PGDBF','MS2','MS3','NMS')))
P('per-iteration mem bits/info bit: '+', '.join(f"{d} {COST[d]['mem']/K:.1f}" for d in('CL2','CL1','FL2','PGDBF','MS2','MS3','NMS')))
P('\n### T3 系統吞吐量 Gb/s（1 GHz、K=33280、C_ov=0；模型）\n');P('| RBER | A: CL2 Pc=4 (39 cyc/it), cap20 | A 受限於 | 所需 MS 平均 Gb/s | B: 16 cyc/it | B: 28 cyc/it | B: 63 cyc/it | PGDBF Pc=4 |');P('|'+'---|'*8)
for rb in RB:
    q=pool('CL2',rb,20,main);g=pool('PGDBF',rb,20,main)
    if not q:continue
    tb=K/(q['it']*39);pf=q['fail']/q['n'];tm=K/(q['fi']*28) if q['fi'] else 1e9;t=min(tb,tm)
    P(f"| {rb*100:.2f}% | {t:.0f} | {'BF' if tb<=tm else 'MS fallback'} | {t*pf:.2g} | {K/q['im']/16:.0f} | {K/q['im']/28:.0f} | {K/q['im']/63:.0f} | {min(K/(g['it']*37),K/(g['fi']*28) if g['fi'] else 1e9):.0f} |")
P('\n### T4 RBER @ FER（log-linear 內插）\n');P('| dec | chan | RBER@1e-2 | RBER@1e-3 | 點 (RBER:err/frames) |');P('|---|---|---|---|---|')
def cross(pts,t):
    pts=sorted(pts)
    for (a,x,_,_),(b,y,_,_) in zip(pts,pts[1:]):
        if x<=t<y: 
            if x==0:return f'>{a*100:.2f}%,<{b*100:.2f}%'
            return f'{100*(a+(b-a)*(math.log(t/x)/math.log(y/x))):.3f}%'
    return '—'
for d in('PGDBF','FL1','FL2','CL1','CL2','MS2','MS3','NMS'):
    for ch in('tlc_CSB_g_r1','qlc_b0_t6_r1'):
        p=[(r['r'],r['ferr']/r['frames'],r['ferr'],r['frames']) for r in R if r['dec']==d and r['chan']==ch and r['grp']=='fine']
        if p:P(f"| {d} | {ch} | {cross(p,1e-2)} | {cross(p,1e-3)} | {'; '.join(f'{a*100:.2f}%:{e}/{n}' for a,_,e,n in sorted(p))} |")
P('\n### T5 其他\n');P('| grp | dec | chan | code | RBER | cap | frames | fail | avg it | p99.9 | col groups | layers | NMS it | sysfail |');P('|'+'---|'*14)
for o in sorted(out,key=lambda o:(o['grp'],o['dec'],o['code'],o['chan'],o['rber'],o['cap'])):
    if o['grp'] in('ext','soft') and o['cap'] not in (12,):P('| '+' | '.join(str(fmt(o[k])) for k in('grp','dec','chan','code','rber','cap','frames','fail','avg_it','p999_it','avg_col_groups','avg_layers','nms_avg_it_same_noise','system_fail'))+' |')
und=sum(r['undetected'] for r in R);P(f"\n總計 {len(R)} 個執行點、{sum(r['frames'] for r in R)} frames；未偵測錯誤 {und}")
open('raw/tables.md','w').write('\n'.join(T));print('\n'.join(T))
