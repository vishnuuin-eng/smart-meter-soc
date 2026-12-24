import sys,json,pathlib,shutil
sys.path.insert(0,str(pathlib.Path(__file__).parent)); import run040 as R
BASE=dict(tail_m=6,tail_l=2.0,in_m=10,diode_m=1,diode_l=2.0,ipb_u=12.0,inb_u=10.5,cm=1.65)
T12L1=dict(tail_m=12,tail_l=1.0,diode_m=2,diode_l=1.0)
VAR={
 "cm150_tail12":dict(cm=1.50,tail_m=12,diode_m=2),
 "cm150_tail12L1":dict(cm=1.50,**T12L1),
 "cm155_tail12L1":dict(cm=1.55,**T12L1),
 "cm160_tail12L1":dict(cm=1.60,**T12L1),
 "cm145_tail12":dict(cm=1.45,tail_m=12,diode_m=2),
 "tail12L1_inb11p5":dict(inb_u=11.5,**T12L1),
 "tail12L1_inb12p5":dict(inb_u=12.5,**T12L1),
 "tail12L1_in8":dict(in_m=8,**T12L1),
 "tail12L1_in9":dict(in_m=9,**T12L1),
 "tail24_in8":dict(tail_m=24,diode_m=4,in_m=8),
 "cm140_in8":dict(cm=1.40,in_m=8),
 "tail12L1_ipb10p5_inb9p5":dict(ipb_u=10.5,inb_u=9.5,**T12L1),
}
def area(P): return P["tail_m"]*10*P["tail_l"]+2*P["in_m"]*40+2320+P["diode_m"]*10*P["diode_l"]+240
out={}
for name,over in VAR.items():
 P=dict(BASE);P.update(over);R.PARAMS.clear();R.PARAMS.update(P)
 names=[R.op_deck(c) for c in ("ss105","ssm40","tt27","ffm40")]+[R.ac_deck(c,"ac") for c in ("ss105","tt27","ffm40")]
 for n in names:
  for ext,sub in (("raw","raw"),("log","logs")):
   f=R.M/sub/f"{n}.{ext}"
   if f.exists(): f.unlink()
 R.run_all(names,name); rec=dict(params=P,area_gate_bias_um2=area(P))
 for c in ("ss105","ssm40","tt27","ffm40"):
  v=R.log_vals(f"op_{c}"); marg={d:round((abs(v[f"@m.xota.{d}.m0[vds]"])-abs(v[f"@m.xota.{d}.m0[vgs]"]-v[f"@m.xota.{d}.m0[vth]"]))*1000,1) for d in R.DEVICES}
  rec[c]=dict(idd_mA=round(-v["i(vdd)"]*1000,4),tail_margin_mV=marg["xmtail"],min_margin_mV=min(marg.values()),min_dev=min(marg,key=marg.get),branch_uA=round(v["@m.xota.xmnc2.m0[id]"]*1e6,2))
 for c in ("ss105","tt27","ffm40"): rec[f"ac_{c}"]=R.ac_metrics(c)
 out[name]=rec; print(name,rec["area_gate_bias_um2"],rec["ss105"],rec["ssm40"]["tail_margin_mV"],rec["ac_ss105"],"PMtt",rec["ac_tt27"]["pm_deg"],"PMff",rec["ac_ffm40"]["pm_deg"],flush=True)
 for n in names:
  for ext,sub in (("spice","decks"),("log","logs"),("raw","raw")):
   f=R.M/sub/f"{n}.{ext}"
   if f.exists(): shutil.copy(f,R.M/sub/f"explore_{name}_{n}.{ext}")
(R.M/"explore_results_b.json").write_text(json.dumps(out,indent=1)); print("DONE B")
