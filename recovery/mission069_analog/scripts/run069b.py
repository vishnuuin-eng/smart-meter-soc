#!/usr/bin/env python3
"""069b: PGA smaller chop switches + OTA inW4 noise. Reuses 045 decks."""
import subprocess,re,json,pathlib,concurrent.futures
import numpy as np
M=pathlib.Path(__file__).parent.parent; REC=M.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
PDK=str(pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice")
def run_one(job):
    name,deck=job; (M/f"decks/{name}.spice").write_text(deck)
    if (M/f"logs/{name}.log").exists() and ((M/f"raw/{name}.raw").exists() or (M/f"raw/{name}.txt").exists()): return name,0
    r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=900)
    (M/f"logs/{name}.log").write_text(r.stdout+r.stderr); return name,r.returncode
def pga_deck(name,cf,vf,variant):
    t=(REC/f"mission045_pga/pga/decks/base_{cf}_tran_{vf}.spice").read_text()
    t=t.replace(".tran 1n 73.2418u",".tran 1n 48.82812u"); t=re.sub(r'write \S+raw',f'write {M}/raw/{name}.raw',t)
    swi,swm={"swi05":("0.5","3.0"),"swi05_swm10":("0.5","1.0"),"swi03_swm10":("0.3","1.0")}[variant]
    return t.replace("w=2.0u l=0.5u",f"w={swi}u l=0.5u").replace("w=3.0u l=0.5u",f"w={swm}u l=0.5u")
jobs=[]
for variant in ("swi05","swi05_swm10","swi03_swm10"):
 for cf in ("ss105","ffm40"):
  for vf in ("dc0","dcp20","dcm20"):
   n=f"pga_{variant}_{cf}_{vf}"; jobs.append((n,pga_deck(n,cf,vf,variant)))
# OTA inW4 noise decks from 069 base deck text transform
for corner,temp in (("ss105",105),("tt27",27)):
 for f in (0,1):
  n=f"noise_inW4_{corner}_f{f}"; t=(M/f"decks/noise_base_{corner}_f{f}.spice").read_text()
  t=t.replace("w=10u l=2u m=24 par=24","w=10u l=2u m=96 par=96").replace(f"noise_base_{corner}_f{f}",n)
  jobs.append((n,t))
with concurrent.futures.ThreadPoolExecutor(4) as ex: print(list(ex.map(run_one,jobs)),flush=True)
# parse raw (same as run069)
def parse_raw(path):
    lines=path.read_text(errors="ignore").splitlines(); vars_=[];i=0
    while i<len(lines):
        if lines[i].startswith("Variables:"):
            i+=1
            while i<len(lines) and not lines[i].startswith("Values:"):
                p=lines[i].split()
                if len(p)>=2: vars_.append(p[1])
                i+=1
            break
        i+=1
    vals=[];i+=1;row=[]
    for ln in lines[i:]:
        p=ln.split()
        if not p: continue
        try: nums=[float(x) for x in p]
        except: continue
        row=nums[1:] if len(row)==0 and len(nums)>=2 else row+nums
        if len(row)>=len(vars_): vals.append(row[:len(vars_)]);row=[]
    a=np.array(vals); return {v:a[:,j] for j,v in enumerate(vars_)}
out={}
for variant in ("swi05","swi05_swm10","swi03_swm10"):
 for cf in ("ss105","ffm40"):
  st={}
  for vf in ("dc0","dcp20","dcm20"):
   dd=parse_raw(M/f"raw/pga_{variant}_{cf}_{vf}.raw");t,v=dd["time"],dd["v(out)"];m=t>=29.29687e-6
   st[vf]=dict(mean=float(np.mean(v[m])),ripple=float((v[m].max()-v[m].min())*1e3),idd=float(-np.mean(dd["i(vdd)"][m])*1e3))
  gp=(st["dcp20"]["mean"]-st["dc0"]["mean"])/.02;gm=(st["dcm20"]["mean"]-st["dc0"]["mean"])/-.02
  out[f"{variant}_{cf}"]=dict(gain_avg=round((gp+gm)/2,4),gain_err_pct=round(((gp+gm)/2/-8-1)*100,3),
    asym_pct=round(abs(gp-gm)/8*100,3),offset_out_uV=round((st["dc0"]["mean"]-1.45)*1e6,1),
    ripple_pp_mV=round(st["dcp20"]["ripple"],2),idd_mA=round(st["dc0"]["idd"],4))
  print(variant,cf,out[f"{variant}_{cf}"],flush=True)
for corner in ("ss105","tt27"):
 for f in (0,1):
  n=f"noise_inW4_{corner}_f{f}";a=np.loadtxt(M/f"raw/{n}.txt");fr=a[:,0];psd=a[:,3]**2
  m=(fr>=1)&(fr<=500); out[n]=dict(uVrms_1_500=round(float(np.sqrt(np.trapz(psd[m],fr[m]))*1e6),3),
    nVrtHz_10kHz=round(float(np.interp(10000,fr,a[:,3]))*1e9,1))
  print(n,out[n])
json.dump(out,open(M/"results/results069b.json","w"),indent=1);print("DONE069b")
