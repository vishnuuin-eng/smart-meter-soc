import pathlib,re
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission033_pm_flicker"
src=(BASE/"mission030_sim/decks/ac_core125_ss105_fnoicor1.spice").read_text()
src_clean=(BASE/"mission030_sim/decks/ac_clean029_ss105_fnoicor1.spice").read_text()
def make(name,txt,subs):
 t=txt
 for a,b in subs:
  assert a in t,(name,a); t=t.replace(a,b,1)
 t=t.replace("acn_core125_ss105_fnoicor1",name).replace("acn_clean029_ss105_fnoicor1",name)
 t=re.sub(r"write \S+",f"write {OUT}/raw/{name}_ac.raw",t)
 t=t.replace("v(out) v(inp)","v(out) v(inp) v(xota.na) v(xota.nd1c) v(xota.nd2c) v(xota.nb) v(xota.no) v(xota.nt)")
 t=re.sub(r"m=(\d+) par=\d+",r"m=\1 par=\1",t)
 (OUT/f"decks/{name}.spice").write_text(t)

# true SC bias: separate pb_tail_in/pb_fold_in as nom deck, nb gen unchanged (Ipb 12u)
BIASMATCH=[("Xota inp out out vdd 0 pb_tail pb_fold nb_cascn",
 "Ipb_t pb_tail_in 0 24u\nXmbpr2 pb_tail_in pb_tail_in vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\nInb_f 0 pb_fold_in 20.73u\nXmbnr2 pb_fold_in pb_fold_in 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2\nXota inp out out vdd 0 pb_tail_in pb_fold_in nb_cascn")]
IN9=[("Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m=13","Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m=9"),
     ("Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m=13","Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m=9")]
IN11=[(a.replace("m=9","m=11")) if False else a for a in []]  # placeholder
def inm(n):
 return [("Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m=13",f"Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m={n}"),
         ("Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m=13",f"Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m={n}")]
RNB68=[("Rnb nb_cascn nx 45k","Rnb nb_cascn nx 68k")]
CL=lambda c:[("Cl out 0 1p",f"Cl out 0 {c}p")]
make("w1_biasmatch_true",src,BIASMATCH)
make("w2_in9_rnb68",src,IN9+RNB68)
make("w3_in9_cl15",src,IN9+CL(1.5))
make("w4_in9_rnb68_cl15",src,IN9+RNB68+CL(1.5))
make("w5_rnb68_cl2",src,RNB68+CL(2))
make("w6_in11",src,inm(11))
make("w7_in7",src,inm(7))
make("w8_biasmatch_in9",src,BIASMATCH+IN9)
make("w9_biasmatch_cl2",src,BIASMATCH+CL(2))
make("w10_biasmatch_rnb68",src,BIASMATCH+RNB68)
print("ok")
