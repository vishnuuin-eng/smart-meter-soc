import sys, json, pathlib, shutil
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import run040 as R
BASE=dict(tail_m=6,tail_l=2.0,in_m=10,diode_m=1,diode_l=2.0,ipb_u=12.0,inb_u=10.5,cm=1.65)
VAR={
 "base":{},
 "tail12_d2":dict(tail_m=12,diode_m=2),
 "tail18_d3":dict(tail_m=18,diode_m=3),
 "tail24_d4":dict(tail_m=24,diode_m=4),
 "tail6L1_d1L1":dict(tail_l=1.0,diode_l=1.0),
 "tail12L1_d2L1":dict(tail_m=12,tail_l=1.0,diode_m=2,diode_l=1.0),
 "tail10L1_ipb7p2":dict(tail_m=10,tail_l=1.0,diode_l=1.0,ipb_u=7.2),
 "tail16L1p5_ipb9":dict(tail_m=16,tail_l=1.5,diode_l=1.5,ipb_u=9.0),
 "in16":dict(in_m=16),
 "in20":dict(in_m=20),
 "tail12_in16":dict(tail_m=12,diode_m=2,in_m=16),
 "ipb9_inb7p875":dict(ipb_u=9.0,inb_u=7.875),
 "ipb6_inb5p25":dict(ipb_u=6.0,inb_u=5.25),
 "cm150":dict(cm=1.50),
 "cm145":dict(cm=1.45),
 "cm140":dict(cm=1.40),
 "cm155_tail12":dict(cm=1.55,tail_m=12,diode_m=2),
 "tail12L1_in12":dict(tail_m=12,tail_l=1.0,diode_m=2,diode_l=1.0,in_m=12),
}
def area(P):
 core=P["tail_m"]*10*P["tail_l"]+2*P["in_m"]*10*2+960+240+160+960
 bias=P["diode_m"]*10*P["diode_l"]+20+120+20+80
 return core+bias
out={}
for name,over in VAR.items():
 P=dict(BASE);P.update(over);R.PARAMS.clear();R.PARAMS.update(P)
 names=[R.op_deck(c) for c in ("ss105","ssm40","tt27")]+[R.ac_deck(c,"ac") for c in ("ss105","tt27")]
 # force rerun: remove cached
 for n in names:
  for ext,sub in (("raw","raw"),("log","logs")):
   f=R.M/sub/f"{n}.{ext}"
   if f.exists(): f.unlink()
 R.run_all(names,name)
 rec=dict(params=P,area_gate_bias_um2=area(P))
 for c in ("ss105","ssm40","tt27"):
  v=R.log_vals(f"op_{c}")
  marg={d:round((abs(v[f"@m.xota.{d}.m0[vds]"])-abs(v[f"@m.xota.{d}.m0[vgs]"]-v[f"@m.xota.{d}.m0[vth]"]))*1000,1) for d in R.DEVICES}
  rec[c]=dict(idd_mA=round(-v["i(vdd)"]*1000,4),tail_margin_mV=marg["xmtail"],min_margin_mV=min(marg.values()),
    min_dev=min(marg,key=marg.get),tail_id_uA=round(v["@m.xota.xmtail.m0[id]"]*1e6,1),
    branch_uA=round(v["@m.xota.xmnc2.m0[id]"]*1e6,2),nt_V=round(v["v(xota.nt)"],3),
    gm_in_uS=round(v["@m.xota.xmp1.m0[gm]"]*1e6,1))
 for c in ("ss105","tt27"): rec[f"ac_{c}"]=R.ac_metrics(c)
 out[name]=rec
 print(name,json.dumps(rec),flush=True)
 # preserve decks/logs/raw with prefix
 for n in names:
  for ext,sub in (("spice","decks"),("log","logs"),("raw","raw")):
   f=R.M/sub/f"{n}.{ext}"
   if f.exists(): shutil.copy(f,R.M/sub/f"explore_{name}_{n}.{ext}")
(R.M/"explore_results.json").write_text(json.dumps(out,indent=1))
print("EXPLORE DONE")
