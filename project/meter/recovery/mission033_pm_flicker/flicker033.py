import re,pathlib,math,json
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
def read_raw(p):
 txt=p.read_text(errors='ignore')
 nv=int(re.search(r'No\. Variables: (\d+)',txt).group(1))
 varsec=txt.split('\nVariables:')[1].split('Values:')[0]
 vars=[l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
 nums=[float(x) for x in re.findall(r'[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+',txt.split('Values:')[1])]
 rows=[nums[i:i+nv] for i in range(0,len(nums)-nv+1,nv)]
 return vars,rows
def psd_at(rows,f):
 # log-log interp inoise (col2)
 for (f1,_,i1),(f2,_,i2) in zip(rows,rows[1:]):
  if f1<=f<=f2:
   fr=math.log(f/f1)/math.log(f2/f1)
   return math.exp(math.log(i1*i1)+(math.log(i2*i2)-math.log(i1*i1))*fr)
 return rows[-1][2]**2
def integ(rows,flo,fhi):
 s=0
 for (f1,_,i1),(f2,_,i2) in zip(rows,rows[1:]):
  if f2<flo or f1>fhi: continue
  a,b=max(f1,flo),min(f2,fhi)
  # approx PSD linear in f over segment (fine, dense log grid)
  pa=i1*i1+(i2*i2-i1*i1)*(a-f1)/(f2-f1); pb=i1*i1+(i2*i2-i1*i1)*(b-f1)/(f2-f1)
  s+=0.5*(pa+pb)*(b-a)
 return math.sqrt(s)
FCHOP=1/2.441406e-6  # chop PWL period 2441.406ns from nom deck
print(f"fchop={FCHOP/1e3:.1f}kHz (period 2441.406ns, SC clk 819.2kHz)")
out={}
for var in ['core125','clean029']:
 for corner in ['tt27','ff105','ffm40','ss105']:
  for fc in [0,1]:
   p=BASE/f"mission030_sim/raw/acn_{var}_{corner}_fnoicor{fc}_noise.raw"
   if not p.exists(): continue
   _,rows=read_raw(p)
   unch=integ(rows,10,500)
   # chopped baseband PSD estimate: sum odd harmonics
   S=0; terms=[]
   for n in range(1,40,2):
    w=8/(math.pi**2*n*n); s=psd_at(rows,n*FCHOP); S+=w*s; terms.append((n,w,math.sqrt(s)*1e9))
   chop_rms=math.sqrt(S*490)
   # fit K,Sth from PSD 100Hz & 100kHz: S=Sth+K/f
   s100=psd_at(rows,100); s100k=psd_at(rows,100000)
   K=(s100-s100k)/(1/100-1/100000); Sth=s100k-K/100000
   key=f"{var}_{corner}_fnoicor{fc}"
   out[key]=dict(unchopped_10_500_uV=unch*1e6,chopped_est_10_500_uV=chop_rms*1e6,
     chopped_psd_nVrtHz=math.sqrt(S)*1e9,psd_100Hz_nV=math.sqrt(s100)*1e9,
     psd_fchop_nV=math.sqrt(psd_at(rows,FCHOP))*1e9,K_V2=K,Sth_nVrtHz=math.sqrt(max(Sth,0))*1e9,
     flicker_corner_kHz=(K/Sth/1e3 if Sth>0 else None),
     SNDR_201mVpk_unch_dB=20*math.log10(0.201/math.sqrt(2)/unch),
     SNDR_201mVpk_chopest_dB=20*math.log10(0.201/math.sqrt(2)/chop_rms),
     SNDR_20mVpk_unch_dB=20*math.log10(0.020/math.sqrt(2)/unch),
     SNDR_20mVpk_chopest_dB=20*math.log10(0.020/math.sqrt(2)/chop_rms))
   print(f"{key:28s} unch={unch*1e6:6.2f}uV chopEst={chop_rms*1e6:.3f}uV psd@fchop={math.sqrt(psd_at(rows,FCHOP))*1e9:.1f}nV corner={out[key]['flicker_corner_kHz']:.0f}kHz SNDR201 unch/chop={out[key]['SNDR_201mVpk_unch_dB']:.1f}/{out[key]['SNDR_201mVpk_chopest_dB']:.1f} SNDR20 {out[key]['SNDR_20mVpk_unch_dB']:.1f}/{out[key]['SNDR_20mVpk_chopest_dB']:.1f}")
json.dump(out,open(BASE/"mission033_pm_flicker/results_flicker.json",'w'),indent=1)
