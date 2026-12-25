#!/usr/bin/env python3
"""Mission050 reduced parallel matrix (CPU shared with parallel missions).
Same decks/functions as run050.py; fewer redundant corners, Pool(6)."""
import json, statistics, itertools, os
from multiprocessing import Pool
import run050 as r
HERE=os.path.dirname(os.path.abspath(__file__))
OTA,IB='ota_drv2',3.0
def call(t):
    fn,args,kw=t
    try: return getattr(r,fn)(*args,**kw)
    except Exception as e: return dict(error=str(e),fn=fn,args=str(args))
def batch(pool,tasks):
    out=pool.map(call,tasks)
    for o in out: print(o,flush=True)
    return out
def main():
    R={'drv_pick':dict(ota=OTA,ibias_uA=IB)}
    with Pool(6) as pool:
        R['drv_ac_pvt']=batch(pool,[('drv_ac',(f"drv_ac_{c}_{t}",),dict(corner=c,temp=t,ota=OTA,ibias=IB))
            for c,t in itertools.product(['tt','ss','ff'],[-40,27,105])]+
            [('drv_ac',(f"drv_ac_tt27_{v}",),dict(corner='tt',temp=27,vdd=v,ota=OTA,ibias=IB)) for v in (3.0,3.6)])
        R['drv_dc_pvt']=batch(pool,[('drv_dc',(f"drv_dc_{c}_{t}",),dict(corner=c,temp=t,ota=OTA,ibias=IB))
            for c,t in itertools.product(['tt','ss','ff'],[-40,27,105])]+
            [('drv_dc',(f"drv_dc_cm{int(cm*100)}",),dict(ota=OTA,ibias=IB,vin=cm)) for cm in (0.5,1.65,2.6)])
        R['drv_noise']=batch(pool,[('drv_op_noise',(f"drv_noise_{c}_{t}",),dict(corner=c,temp=t,ota=OTA,ibias=IB))
            for c,t in [('tt',27),('ss',105),('ff',-40)]])
        R['drv_sc']=batch(pool,[('drv_sc',(f"drv_sc_{c}_{t}_{s}",),dict(corner=c,temp=t,ota=OTA,ibias=IB,
            vin=1.81 if s=='p' else 1.49)) for c,t in [('tt',27),('ss',105),('ss',-40)] for s in ('p','n')]+
            [('drv_sc',("drv_sc_cb40_tt27",),dict(ota=OTA,ibias=IB,cb='40p'))])
        mc=batch(pool,[('drv_dc',(f"drv_mc_{k}",),dict(ota=OTA,ibias=IB,mm=1)) for k in range(12)])
        vals=[m['offset_mV'] for m in mc if 'offset_mV' in m]
        R['drv_mc_offset']=dict(n=len(vals),mean_mV=statistics.mean(vals),sigma_mV=statistics.pstdev(vals),vals=vals)
        json.dump(R,open(f"{HERE}/results.json","w"),indent=1,default=str)
        subs=('bandgap','bandgap_big','bandgap_casc','bandgap_casc2','bandgap_casc9','bandgap_casc5')
        R['bg_ac']=batch(pool,[('bg_deck',(f"bg_ac_{s}_tt27",),dict(sub=s,mode='ac')) for s in subs]+
            [('bg_deck',(f"bg_ac_casc9_{c}_{t}",),dict(sub='bandgap_casc9',corner=c,temp=t,mode='ac'))
             for c,t in [('ss',105),('ss',-40),('ff',-40)]])
        R['bg_noise']=batch(pool,[('bg_deck',(f"bg_noise_{s}_tt27",),dict(sub=s,mode='noise')) for s in subs]+
            [('bg_deck',("bg_noise_casc9_ss105",),dict(sub='bandgap_casc9',corner='ss',temp=105,mode='noise'))])
        R['bg_line']=batch(pool,[('bg_deck',(f"bg_line_{s}_{v}",),dict(sub=s,vdd=v,mode='op'))
            for s in ('bandgap','bandgap_casc9') for v in (3.0,3.3,3.6)])
        R['bg_pvt']=batch(pool,[('bg_deck',(f"bg_pvt_{c}_{t}",),dict(sub='bandgap_casc9',corner=c,temp=t,mode='op',r2len=1269))
            for c,t in itertools.product(['tt','ss','ff'],[-40,27,105])])
        R['bg_start_cpg50']=batch(pool,[('bg_deck',(f"bg_start_{c}_{t}_{rp}",),dict(sub='bandgap_casc9',corner=c,temp=t,ramp=rp,mode='tran',r2len=1269))
            for c,t in [('tt',27),('ss',-40),('ss',105),('ff',-40)] for rp in ('1u','20u')])
        R['bg_start_slow']=batch(pool,[('bg_deck',("bg_slow_200u",),dict(sub='bandgap_casc9',ramp='200u',mode='tran',r2len=1269))])
        trim=[]
        for code in (-16,-8,0,8,16):
            rl=1269+code*6
            ops=batch(pool,[('bg_deck',(f"bg_trim_{code}_{t}",),dict(sub='bandgap_casc9',temp=t,mode='op',r2len=rl)) for t in (-40,27,105)])
            v27=ops[1]['vref']; box=(max(o['vref'] for o in ops)-min(o['vref'] for o in ops))/v27/145*1e6
            trim.append(dict(code=code,r2len=rl,vref_m40=ops[0]['vref'],vref_27=v27,vref_105=ops[2]['vref'],box_TC_ppmK=box))
        R['bg_trim']=trim
        mc=batch(pool,[('bg_deck',(f"bg_mc_{k}",),dict(sub='bandgap_casc9',mode='op',mm=1,r2len=1269)) for k in range(12)])
        vals=[m['vref'] for m in mc if 'vref' in m]
        R['bg_mc']=dict(n=len(vals),mean=statistics.mean(vals),sigma_mV=statistics.pstdev(vals)*1e3,vals=vals)
        json.dump(R,open(f"{HERE}/results.json","w"),indent=1,default=str)
        variants={'base':(1,1,3,4,1),'t2x2':(1,2,3,4,1),'t1t2x2':(2,2,3,4,1),
                  't2x2_ln6_lp2':(1,2,2,6,1),'t1t2x2_ld2':(2,2,3,4,2),'t2x3':(1,3,3,4,1)}
        R['comp_var_ssm40']={}
        for nm,p in variants.items():
            R['comp_var_ssm40'][nm]=batch(pool,[('comp',(f"comp_{nm}_ssm40_{int(v*1e6)}u",),dict(vid=v,params=p)) for v in (1e-3,5e-3)])
        PICK=(1,2,3,4,1); R['comp_pick']=PICK
        R['comp_pick_pvt']=batch(pool,[('comp',(f"comp_pick_{c}_{t}_1m",),dict(corner=c,temp=t,vid=1e-3,params=PICK))
            for c,t in itertools.product(['tt','ss','ff'],[-40,27,105])]+
            [('comp',("comp_pick_tt27_5m",),dict(corner='tt',temp=27,vid=5e-3,params=PICK)),
             ('comp',("comp_pick_ssm40_5m",),dict(corner='ss',temp=-40,vid=5e-3,params=PICK))])
        kick=[]
        for nm,p,neut in [('base',variants['base'],None),('pick',PICK,None),('pick_neut20f',PICK,'20f'),
                          ('pick_neut40f',PICK,'40f'),('pick_ld2',(1,2,3,4,2),None)]:
            out=batch(pool,[('comp',(f"comp_kick_{nm}_tt27",),dict(corner='tt',temp=27,vid=5e-3,params=p,kick_c='2p',neut=neut))])
            out[0]['variant']=nm; kick+=out
        out=batch(pool,[('comp',("comp_kick_pick_ssm40",),dict(corner='ss',temp=-40,vid=5e-3,params=PICK,kick_c='2p'))])
        out[0]['variant']='pick_ssm40'; kick+=out
        R['comp_kick']=kick
        R['comp_bgfed']=batch(pool,[('comp',(f"comp_bgfed_{c}_{t}_1m",),dict(corner=c,temp=t,vid=1e-3,params=PICK,bgfed=True))
            for c,t in [('tt',27),('ss',-40),('ss',105),('ff',-40)]]+
            [('comp',("comp_bgfed_tt27_5m",),dict(corner='tt',temp=27,vid=5e-3,params=PICK,bgfed=True)),
             ('comp',("comp_bgfed_ssm40_5m",),dict(corner='ss',temp=-40,vid=5e-3,params=PICK,bgfed=True))])
    json.dump(R,open(f"{HERE}/results.json","w"),indent=1,default=str)
    print("DONE")
if __name__=='__main__': main()
