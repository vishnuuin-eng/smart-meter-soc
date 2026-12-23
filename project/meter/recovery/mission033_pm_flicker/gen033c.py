import pathlib,re
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission033_pm_flicker"
def make(name,srcfile,subs,noise=False):
 t=(BASE/f"mission030_sim/decks/{srcfile}").read_text()
 for a,b in subs:
  assert a in t,(name,a); t=t.replace(a,b,1)
 t=re.sub(r"acn_\w+",name,t,count=1)
 t=re.sub(r"write \S+",f"write {OUT}/raw/{name}_{'noise' if noise else 'ac'}.raw",t)
 if not noise:
  t=t.replace("v(out) v(inp)","v(out) v(inp) v(xota.na) v(xota.nd1c) v(xota.nd2c) v(xota.nb) v(xota.no) v(xota.nt) v(xota.nd1a) v(xota.nd2a)")
  t=t.replace("print i(vdd) v(out) v(nb_cascn)","print i(vdd) v(out) v(nb_cascn) v(xota.na) v(xota.no) v(xota.nb) v(xota.nd1a) v(xota.nd2a) v(xota.nd1c) v(xota.nd2c) v(xota.nt)")
 t=re.sub(r"m=(\d+) par=\d+",r"m=\1 par=\1",t)
 (OUT/f"decks/{name}.spice").write_text(t)
BIASMATCH=[("Xota inp out out vdd 0 pb_tail pb_fold nb_cascn",
 "Ipb_t pb_tail_in 0 24u\nXmbpr2 pb_tail_in pb_tail_in vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\nInb_f 0 pb_fold_in 20.73u\nXmbnr2 pb_fold_in pb_fold_in 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2\nXota inp out out vdd 0 pb_tail_in pb_fold_in nb_cascn")]
for corner in ['tt27','ff105','ffm40']:
 make(f"x_core125_{corner}_biasmatch",f"ac_core125_{corner}_fnoicor1.spice",BIASMATCH)
make("x_clean029_ss105_biasmatch","ac_clean029_ss105_fnoicor1.spice",BIASMATCH)
make("x_clean029_tt27_biasmatch","ac_clean029_tt27_fnoicor1.spice",BIASMATCH)
# ss-40: derive from ss105 deck temp
make("x_core125_ssm40_biasmatch","ac_core125_ss105_fnoicor1.spice",BIASMATCH+[(".options temp=105",".options temp=-40")])
make("x_core125_ssm40_base","ac_core125_ss105_fnoicor1.spice",[(".options temp=105",".options temp=-40")])
# noise at true bias ss105 f1/f0, and in9 noise
make("n_ss105_f1_biasmatch","noise_core125_ss105_fnoicor1.spice",BIASMATCH,noise=True)
make("n_ss105_f0_biasmatch","noise_core125_ss105_fnoicor0.spice",BIASMATCH,noise=True)
IN9=[("Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m=13","Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m=9"),
     ("Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m=13","Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m=9")]
make("n_ss105_f1_in9","noise_core125_ss105_fnoicor1.spice",IN9,noise=True)
make("n_ss105_f1_in9_biasmatch","noise_core125_ss105_fnoicor1.spice",BIASMATCH+IN9,noise=True)
print("ok")
