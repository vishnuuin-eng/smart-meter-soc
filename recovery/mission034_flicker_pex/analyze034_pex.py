import pathlib,re,math,json,bisect
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission034_flicker_pex"
def read_raw(p):
    txt=p.read_text(errors='ignore')
    nv=int(re.search(r'No\. Variables: (\d+)',txt).group(1)); cx='Flags: complex' in txt
    varsec=txt.split('\nVariables:')[1].split('Values:')[0]
    vars=[l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
    nums=[float(x) for x in re.findall(r'[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+',txt.split('Values:')[1])]
    per=nv*(2 if cx else 1)
    return vars,[nums[i:i+per] for i in range(0,len(nums)-per+1,per)],cx
def ac_metrics(p):
    vars,rows,cx=read_raw(p)
    def c(r,name): i=vars.index(name); return complex(r[2*i],r[2*i+1])
    pts=[(r[0],c(r,'v(out)')/(c(r,'v(inp)')-c(r,'v(out)'))) for r in rows]
    gain=20*math.log10(abs(pts[0][1])); ugb=pm=None
    for (f1,a1),(f2,a2) in zip(pts,pts[1:]):
        if abs(a1)>=1>=abs(a2):
            fr=math.log(abs(a1))/(math.log(abs(a1))-math.log(abs(a2)))
            ugb=f1*(f2/f1)**fr
            ph=lambda a:math.degrees(math.atan2(a.imag,a.real))
            pm=180+ph(a1)+(ph(a2)-ph(a1))*fr; break
    return dict(gain_dB=gain,ugb_MHz=ugb/1e6,PM_deg=pm)
T=1220.7031
def D_of(p):
    vars,rows,_=read_raw(p)
    ti=vars.index('time'); oi=vars.index('v(out)'); ii=vars.index('i(vdd)')
    t=[r[ti]*1e9 for r in rows]; v=[r[oi] for r in rows]
    def interp(x):
        i=bisect.bisect_left(t,x)
        return v[0] if i==0 else v[-1] if i>=len(t) else v[i-1]+(v[i]-v[i-1])*(x-t[i-1])/(t[i]-t[i-1])
    vs=[interp(n*T+1140) for n in range(12)]
    diffs=[vs[i+1]-vs[i] for i in range(11)][3:]
    signs=[1,-1,1,-1,1,-1,1,-1]
    dx=[(d-s*0.2)*1e6 for d,s in zip(diffs,signs)]
    pair=[(dx[i]+dx[i+1])/2 for i in range(0,8,2)]
    cur=[r[ii] for r in rows[len(rows)//2:]]
    return dict(D_uv=sum(pair)/4,pair_uv=pair,idd_mA=-sum(cur)/len(cur)*1000)
res={"ac":{},"d":{}}
for p in sorted((OUT/'raw').glob('ac_*_ac.raw')):
    res["ac"][p.stem[:-3]]=ac_metrics(p)
for p in sorted((OUT/'raw').glob('d_*.raw')):
    res["d"][p.stem]=D_of(p)
json.dump(res,open(OUT/'results_pex.json','w'),indent=1)
for corner in ["tt27","ss105","ff105"]:
    b=res["ac"][f"ac_{corner}_base"]
    print(f"\n{corner} base(Cl3,biasmatch) gain={b['gain_dB']:.1f} UGB={b['ugb_MHz']:.2f} PM={b['PM_deg']:.1f}")
    for mode in ["nd1","nd2","both","out"]:
        row=[]
        for cf in [10,30,100,300,1000]:
            r=res["ac"][f"ac_{corner}_{mode}{cf}f"]
            row.append(f"{cf}f:PM{r['PM_deg']:.1f}/U{r['ugb_MHz']:.2f}/G{r['gain_dB']:.1f}")
        print(f"  {mode:5s} "+"  ".join(row))
print("\nD tran (Cl3):")
for k in sorted(res["d"]):
    r=res["d"][k]; print(f"  {k:22s} D={r['D_uv']:+8.1f}uV IDD={r['idd_mA']:.3f}mA pairs={[round(x) for x in r['pair_uv']]}")
