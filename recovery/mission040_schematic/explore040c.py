import sys,json,pathlib,shutil
sys.path.insert(0,str(pathlib.Path(__file__).parent)); import run040 as R
BASE=dict(tail_m=6,tail_l=2.0,in_m=10,diode_m=1,diode_l=2.0,ipb_u=12.0,inb_u=10.5,cm=1.65)
VAR={
 "tail16L1_d2ipb9_in8":dict(tail_m=16,tail_l=1.0,diode_m=2,diode_l=1.0,ipb_u=9.0,in_m=8),
 "tail16L1_d2ipb9_in9":dict(tail_m=16,tail_l=1.0,diode_m=2,diode_l=1.0,ipb_u=9.0,in_m=9),
 "tail20L1_d2ipb7p2_in8":dict(tail_m=20,tail_l=1.0,diode_m=2,diode_l=1.0,ipb_u=7.2,in_m=8),
 "tail12L1_in8_cm160":dict(tail_m=12,tail_l=1.0,diode_m=2,diode_l=1.0,in_m=8,cm=1.60),
 "tail12L1_in8_cm155":dict(tail_m=12,tail_l=1.0,diode_m=2,diode_l=1.0,in_m=8,cm=1.55),
 "tail12L1_in8_inb11p5":dict(tail_m=12,tail_l=1.0,diode_m=2,diode_l=1.0,in_m=8,inb_u=11.5),
 "tail12L1_in7":dict(tail_m=12,tail_l=1.0,diode_m=2,diode_l=1.0,in_m=7),
 "cm150_tail12_in9":dict(cm=1.50,tail_m=12,diode_m=2,in_m=9),
}
def area(P): return P["tail_m"]*10*P["tail_l"]+2*P["in_m"]*20+2320+P["diode_m"]*10*P["diode_l"]+240
out={}
for name,over in VAR.items():
 P=dict(BASE);P.update(over);R.PARAMS.clear();R.PARAMS.update(P)
 names=[R.op_deck(c) for c in ("ss105","ssm40","tt27","ffm40","ff105")]+[R.ac_deck(c,"ac") for c in ("ss105","tt27","ffm40")]+[R.ac_deck("ss105","noise")]
 for n in names:
  for ext,sub in (("raw","raw"),("log","logs")):
   f=R.M/sub/f"{n}.{ext}"
   if f.exists(): f.unlink()
 R.run_all(names,name); rec=dict(params=P,area_gate_bias_um2=area(P))
 for c in ("ss105","ssm40","tt27","ffm40","ff105"):
  v=R.log_vals(f"op_{c}"); marg={d:round((abs(v[f"@m.xota.{d}.m0[vds]"])-abs(v[f"@m.xota.{d}.m0[vgs]"]-v[f"@m.xota.{d}.m0[vth]"]))*1000,1) for d in R.DEVICES}
  rec[c]=dict(idd_mA=round(-v["i(vdd)"]*1000,4),tail_margin_mV=marg["xmtail"],min_margin_mV=min(marg.values()),min_dev=min(marg,key=marg.get),branch_uA=round(v["@m.xota.xmnc2.m0[id]"]*1e6,2),gm_in_uS=round(v["@m.xota.xmp1.m0[gm]"]*1e6,1))
 for c in ("ss105","tt27","ffm40"): rec[f"ac_{c}"]=R.ac_metrics(c)
 # noise PSD spot
 import numpy as np,math
 d=R.parse_raw(R.M/"raw/noise_ss105.raw"); f=d["frequency"].real; psd=np.abs(d["inoise_spectrum"])
 rec["noise_ss105_nV"]= {str(fq):round(float(np.exp(np.interp(math.log(fq),np.log(f),np.log(psd))))*1e9,1) for fq in (100,1000,409600)}
 out[name]=rec; print(name,rec["area_gate_bias_um2"],rec["ss105"],rec["ssm40"]["tail_margin_mV"],rec["ac_ss105"],"PMtt/ff",rec["ac_tt27"]["pm_deg"],rec["ac_ffm40"]["pm_deg"],rec["noise_ss105_nV"],flush=True)
 for n in names:
  for ext,sub in (("spice","decks"),("log","logs"),("raw","raw")):
   f=R.M/sub/f"{n}.{ext}"
   if f.exists(): shutil.copy(f,R.M/sub/f"explore_{name}_{n}.{ext}")
(R.M/"explore_results_c.json").write_text(json.dumps(out,indent=1)); print("DONE C")
