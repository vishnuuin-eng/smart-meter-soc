#!/usr/bin/env python3
"""Mission140B probe: verify shield-fix evidence on disk.
Checks DRC geometry=0 (48 density), LVS match, area, PEX bch-vout
coupling, dyn ripple/mean vs sch anchor + M139, startup nb."""
import json, pathlib, re, collections
import xml.etree.ElementTree as ET
HERE=pathlib.Path(__file__).parent
ok=True
def chk(name,cond,detail=""):
    global ok; ok=ok and bool(cond)
    print(("PASS " if cond else "FAIL ")+name,detail)
info=json.load(open(HERE/'info140_bg.json'))
chk("area==713763 (vs M136)",info['area_um2']==713763,info['area_um2'])
root=ET.parse(HERE/'drc140_bg.lyrdb').getroot(); cats=collections.Counter()
for item in root.iter('item'): cats[item.find('category').text.strip()]+=1
geom={k:v for k,v in cats.items() if 'DCF' not in k and not re.search(r"'M[1-5]\.4'|'MT\.3'",k)}
chk("DRC geometry 0",not geom,f"total={sum(cats.values())} cats={dict(cats)}")
chk("LVS match","Congratulations! Netlists match." in (HERE/'lvs140_bg.log').read_text())
pex=(HERE/'pex_bg140.spice').read_text()
def coup(a,b):
    tot=0.0
    for l in pex.splitlines():
        p=l.split()
        if len(p)==4 and p[0].startswith('Cp') and {p[1],p[2]}=={a,b}:
            tot+=float(p[3][:-1])*(1000 if p[3].endswith('p') else 1)
    return tot
chk("bch-vout <=1.2fF (M139 19.33)",coup('bch','vout')<=1.2,f"{coup('bch','vout'):.3f}fF")
chk("bchb-vout <=0.1fF",coup('bchb','vout')<=0.1,f"{coup('bchb','vout'):.3f}fF")
res={r['name']:r for r in json.load(open(HERE/'results140.json'))}
sch=res['bg140_dyn_tt27_sch']
chk("sch anchor tt27 ~1.216409/101.9uVpp",
    abs(sch['vout_mean']-1.216409)<2e-6 and abs(sch['vout_pp_lastcyc_uV']-101.9)<2,
    f"{sch['vout_mean']:.6f}V {sch['vout_pp_lastcyc_uV']}uVpp")
for c in [f"{x}{t}" for x in ("tt","ss","ff") for t in (-40,27,105)]:
    r=res[f'bg140_dyn_{c}_pex']
    print(f" dyn {c} pex mean={r['vout_mean']:.6f} ripple={r['vout_pp_lastcyc_uV']}uVpp idd={r['idd_uA']}uA")
tt=res['bg140_dyn_tt27_pex']
chk("tt27 ripple <300uVpp (M139 3302)",tt['vout_pp_lastcyc_uV']<300,tt['vout_pp_lastcyc_uV'])
chk("tt27 dyn shift vs sch <0.3mV",abs(tt['vout_mean']-sch['vout_mean'])<0.3e-3,
    f"{(tt['vout_mean']-sch['vout_mean'])*1e3:+.3f}mV")
for c in ('tt27','ss105','ff-40'):
    r=res[f'bg140_start_{c}_pex']
    print(f" start {c} nbA_ov={r['nbA_overshoot_mV']}mV vrefA_ov={r['vrefA_overshoot_mV']}mV settle={r['vout_settle1mV_us']}us")
print("PROBE140", "PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
