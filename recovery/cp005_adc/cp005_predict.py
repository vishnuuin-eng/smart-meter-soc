#!/usr/bin/env python3
"""CP005 SNDR prediction (ESTIMATE): CP004 behavioural simulate() with
measured equivalents. White: sigma_equiv total sqrt(77.9^2+64^2)=100.8
uV/sample (OTA alias-summed + kT/C). Flicker: record-normalised RMS
24.9 uV (in-band ND 13.36 uV / 0.537 in-band fraction of CP004 1/f
definition). Ref: 11.7 uV/sample bound. M=32 paired seed 20261224."""
import os,sys,json,math
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,os.path.join(HERE,'..','cp004_adc'))
import cp004_adc as C4
OUT=json.load(open(os.path.join(HERE,'cp005_results.json')))
configs=[
 ('cp004_baseline',dict()),
 ('measured_white_only',dict(white_noise_uv=100.8)),
 ('measured_white_flicker',dict(white_noise_uv=100.8,flicker_rms_uv=24.9)),
 ('measured_white_flicker_ref',dict(white_noise_uv=100.8,flicker_rms_uv=24.9,ref_noise_uv=11.7)),
 ('cp004_227uV_white',dict(white_noise_uv=227.0)),
]
res={}
for label,kw in configs:
    for amp in (201.0,20.0):
        row=C4.compute_row(label,'cp005_predict',tone_hz=225.0,amp_mv=amp,M=32,seed=20261224,**kw)
        s=row['sndr']; res[f'{label}_{int(amp)}mV']=dict(sndr_med=s['med'],sndr_min=s['min'],
            pass85=s['pass85'],noise_rms_uv=row['noise_rms_uv']['med'],nd_rms_uv=row['nd_rms_uv']['med'])
        print(label,amp,res[f'{label}_{int(amp)}mV'],flush=True)
OUT['predict']=res
json.dump(OUT,open(os.path.join(HERE,'cp005_results.json'),'w'),indent=1)
