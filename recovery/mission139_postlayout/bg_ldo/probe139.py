#!/usr/bin/env python3
"""Mission139 probe: rerun two fast checks and compare to REPORT values.
1) LDO136 tt27 intent+PEX PSRRmin (expect ~30.26dB, FAIL vs 30 gate margin)
2) LDO136 ss105 as-drawn na-short OP (expect latch vout<0)
3) BG x1 chosen tt27 static noise fnoicor=1 (expect 84.84uV 0.1-500Hz)"""
import math, pathlib, re, subprocess, sys
HERE=pathlib.Path(__file__).resolve().parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
ok=True
for name,deck in [('ldo_pex_tt27_v3p3_il5m',None),('ldo_asdrawn_ss105_v3p3_il5m',None),
                  ('bg_noise_x1chosen_tt27_sch_f1',None)]:
    r=subprocess.run([NG,'-b',str(HERE/f'decks/{name}.spice')],capture_output=True,text=True,timeout=600)
    if 'ldo_pex' in name:
        rows=[[float(x) for x in l.split()] for l in open(HERE/f'raw/{name}.csv') if l.split()]
        pts=[(x[0],-20*math.log10(max(x[1],1e-12))) for x in rows if 100<=x[0]<=1e7]
        mn=min(pts,key=lambda x:x[1]); print(name,'PSRRmin',round(mn[1],2),'dB @',round(mn[0]),'Hz')
        ok &= abs(mn[1]-30.26)<0.1
    elif 'asdrawn' in name:
        m=re.search(r'v\(out\)\s*=\s*([-0-9.eE+]+)',r.stdout)
        print(name,'vout',m.group(1) if m else None,'(latch expected)')
        ok &= m and float(m.group(1))<0
    else:
        rows=[[float(x) for x in l.split()] for l in open(HERE/f'raw/{name}.csv') if l.split()]
        f=[x[0] for x in rows]; psd=[x[1]**2 for x in rows]
        tot=sum(0.5*(psd[i]+psd[i+1])*(f[i+1]-f[i]) for i in range(len(f)-1) if f[i]>=0.1 and f[i+1]<=500.5)
        print(name,'noise 0.1-500Hz',round(math.sqrt(tot)*1e6,2),'uVrms')
        ok &= abs(math.sqrt(tot)*1e6-84.84)<0.5
print('PROBE', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
