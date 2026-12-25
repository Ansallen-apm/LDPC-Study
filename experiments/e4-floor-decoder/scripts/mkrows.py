# builds dse_rows.csv (format: dse/README.md) from data/*.jsonl
import json,csv,glob,os,math
from scipy.stats import beta
from an_wf import cross
H='exp,config_id,code,payload_bytes,rate,dv,Z,dec,qm,qp,amp,num,iters,par,D,fclk_mhz,lib,channel,rber,mi,metric,value,ci_lo,ci_hi,n,errors,seed,evidence,note'.split(',')
def cp(k,n): return (0 if k==0 else beta.ppf(.025,k,n-k+1)),beta.ppf(.975,k+1,n-k) if k<n else 1
def base(j):
    p=dict(x.split('=') for x in j['txt'].split('+')[0].split('/')[0].split(','));lut='t' in p
    it=sum(int(dict(x.split('=') for x in s.split('/')[0].split(',')).get('i',20)) for s in j['txt'].split('+'))
    return dict(exp='E4',config_id=j['spec'],code=j['code'],payload_bytes=4096,rate=0.8904,dv=4,Z=256,dec='nms',qm=p.get('qm',4),qp=p.get('qp',6),amp=p['a'],num='' if lut else p.get('n',12),iters=it,channel=j['chan'].replace('.dmc','')+('+eps%g'%j['eps'] if j['eps'] else ''),rber='%.6g'%j['rber'],mi=j['mi'],seed=j['seed'])
R=[];note0={}
for f in ['wf_final','wf_outlier','disc60','mc_a7_orth','mc_u8_C4','mc_u8_C4b','mc_u8_orth','mc_u8_list','mc_soft','mc_a5n11','wf_cover','scan_wf_bsc','scan2_wf','scan2_wf_soft','scan3_wf','is_final_bsc','is_soft','is_orth55','is_tune_u8','is_tune_n11','is_tune_ret']:
    fn='data/%s.jsonl'%f
    if not os.path.exists(fn): continue
    for l in open(fn):
        j=json.loads(l);b=base(j);b['note']='spec %s; file %s'%(j['txt'].replace(',',' '),f)+('; tuning seed' if j['seed']==7 else '')
        if j['mode']=='is':
            bad=j['rel']>.2 or j['maxshare']>.1
            R.append(dict(b,metric='fer_is',value='%.4g'%j['is'],ci_lo='%.4g'%max(0,j['is']-1.96*j['se']),ci_hi='%.4g'%(j['is']+1.96*j['se']),n=j['frames'],errors=j['ferr'],evidence='is',note=b['note']+'; listed sets only'+('; FAILS IS quality gate' if bad else '')))
        else:
            lo,hi=cp(j['ferr'],j['frames']);R.append(dict(b,metric='fer_mc',value='%.4g'%j['fer'],ci_lo='%.4g'%lo,ci_hi='%.4g'%hi,n=j['frames'],errors=j['ferr'],evidence='measured',note=b['note']+'; floor-type %d; undetected %d'%(j['ferr']-j['big'],j['und'])))
            if f=='wf_final': R.append(dict(b,metric='avg_iters',value='%.4g'%j['avgit'],n=j['frames'],errors=j['ferr'],evidence='measured'))
D={}
for l in open('data/wf_final.jsonl'):
    j=json.loads(l);D.setdefault((j['code'],j['chan'].split('_r3_')[0],j['spec']),[]).append(j)
for k,v in D.items():
    c=cross([(j['rber'],j['fer']) for j in v],1e-2)
    if c: b=base(v[0]);b.update(channel=k[1]+('_r3' if k[1]!='bsc' else ''),rber='',mi='',metric='rber_at_fer1e-2',value='%.6f'%c,evidence='measured',note='log-linear interpolation, common frames; spec '+v[0]['txt'].replace(',',' '));R.append(b)
w=csv.DictWriter(open('dse_rows.csv','w'),H);w.writeheader();w.writerows(R);print(len(R),'rows')
