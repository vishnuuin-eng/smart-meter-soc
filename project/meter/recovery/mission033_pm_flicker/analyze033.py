import re,pathlib,math,json,sys
OUT=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission033_pm_flicker"
def read_raw(p):
 txt=p.read_text(errors='ignore')
 nv=int(re.search(r'No\. Variables: (\d+)',txt).group(1))
 cx='Flags: complex' in txt
 varsec=txt.split('\nVariables:')[1].split('Values:')[0]
 vars=[l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
 nums=[float(x) for x in re.findall(r'[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+',txt.split('Values:')[1])]
 per=nv*(2 if cx else 1)
 rows=[nums[i:i+per] for i in range(0,len(nums)-per+1,per)]
 return vars,rows,cx
def ac_metrics(p):
 vars,rows,cx=read_raw(p)
 def cplx(r,name):
  i=vars.index(name); return complex(r[2*i],r[2*i+1])
 pts=[]
 for r in rows:
  f=r[0]; vo=cplx(r,'v(out)'); vi=cplx(r,'v(inp)')
  pts.append((f,vo/(vi-vo)))
 gain=20*math.log10(abs(pts[0][1]))
 ugb=pm=None
 for (f1,a1),(f2,a2) in zip(pts,pts[1:]):
  if abs(a1)>=1>=abs(a2):
   fr=math.log(abs(a1))/(math.log(abs(a1))-math.log(abs(a2)))
   ugb=f1*(f2/f1)**fr
   ph1=math.degrees(math.atan2(a1.imag,a1.real)); ph2=math.degrees(math.atan2(a2.imag,a2.real))
   pm=180+ph1+(ph2-ph1)*fr; break
 # -3dB freq rel DC gain
 f3=None; g0=abs(pts[0][1])
 for (f1,a1),(f2,a2) in zip(pts,pts[1:]):
  if abs(a1)>=g0/math.sqrt(2)>=abs(a2): f3=f1; break
 return dict(gain_dB=gain,ugb_MHz=ugb/1e6,PM_deg=pm,f3dB_Hz=f3)
res={}
for p in sorted((OUT/'raw').glob('*_ac.raw')):
 name=p.stem[:-3]
 log=(OUT/f'logs/{name}.log').read_text(errors='ignore')
 m=re.search(r'i\(vdd\) = ([-\d.e+]+)',log); idd=-float(m.group(1))*1000 if m else None
 m2=re.search(r'v\(nb_cascn\) = ([-\d.e+]+)',log)
 res[name]={**ac_metrics(p),'idd_mA':idd,'v_nb_cascn':float(m2.group(1)) if m2 else None}
 print(f"{name:22s} gain={res[name]['gain_dB']:6.1f}dB UGB={res[name]['ugb_MHz']:5.2f}MHz PM={res[name]['PM_deg']:5.1f} IDD={idd:.3f}mA nb={res[name]['v_nb_cascn']}")
json.dump(res,open(OUT/'results_ac.json','w'),indent=1)
