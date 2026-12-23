import pathlib,re
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission033_pm_flicker"
def make(name,srcfile,subs):
 t=(BASE/f"mission030_sim/decks/{srcfile}").read_text()
 for a,b in subs:
  assert a in t,(name,a); t=t.replace(a,b,1)
 t=re.sub(r"acn_\w+",name,t,count=1)
 t=re.sub(r"write \S+",f"write {OUT}/raw/{name}_ac.raw",t)
 t=t.replace("v(out) v(inp)","v(out) v(inp) v(xota.na) v(xota.nd1c) v(xota.nd2c) v(xota.nb) v(xota.no) v(xota.nt)")
 t=re.sub(r"m=(\d+) par=\d+",r"m=\1 par=\1",t)
 (OUT/f"decks/{name}.spice").write_text(t)
def BM(tail=24,fold=20.73):
 return [("Xota inp out out vdd 0 pb_tail pb_fold nb_cascn",
 f"Ipb_t pb_tail_in 0 {tail}u\nXmbpr2 pb_tail_in pb_tail_in vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\nInb_f 0 pb_fold_in {fold}u\nXmbnr2 pb_fold_in pb_fold_in 0 0 nfet_03v3 w=11u l=7.9u m=2 par=2\nXota inp out out vdd 0 pb_tail_in pb_fold_in nb_cascn")]
def inm(n): return [("Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m=13",f"Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m={n}"),
 ("Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m=13",f"Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m={n}")]
CL=lambda c:[("Cl out 0 1p",f"Cl out 0 {c}p")]
def clamp(w): return [(f"Xcla0 nd1a nd1a cla0 vss nfet_03v3 w=10u",f"Xcla0 nd1a nd1a cla0 vss nfet_03v3 w={w}u"),
 (f"Xcla1 cla0 cla0 vss vss nfet_03v3 w=10u",f"Xcla1 cla0 cla0 vss vss nfet_03v3 w={w}u"),
 (f"Xclb0 nd2a nd2a clb0 vss nfet_03v3 w=10u",f"Xclb0 nd2a nd2a clb0 vss nfet_03v3 w={w}u"),
 (f"Xclb1 clb0 clb0 vss vss nfet_03v3 w=10u",f"Xclb1 clb0 clb0 vss vss nfet_03v3 w={w}u")]
def brsw(w): return [(s.replace("w=3.0u",f"w={w}u")) for s in []] or [
 ("Xswm1n nd1a chbr nd1c vss nfet_03v3 w=3.0u",f"Xswm1n nd1a chbr nd1c vss nfet_03v3 w={w}u"),
 ("Xswm2n nd1a chbr_b nd2c vss nfet_03v3 w=3.0u",f"Xswm2n nd1a chbr_b nd2c vss nfet_03v3 w={w}u"),
 ("Xswm3n nd2a chbr nd2c vss nfet_03v3 w=3.0u",f"Xswm3n nd2a chbr nd2c vss nfet_03v3 w={w}u"),
 ("Xswm4n nd2a chbr_b nd1c vss nfet_03v3 w=3.0u",f"Xswm4n nd2a chbr_b nd1c vss nfet_03v3 w={w}u")]
MIRHALF=[("Xmpc1 na na nb nb pfet_03v3 w=11.1803u l=4.4721u m=24","Xmpc1 na na nb nb pfet_03v3 w=11.1803u l=4.4721u m=12"),
 ("Xmpc2 out na no no pfet_03v3 w=11.1803u l=4.4721u m=24","Xmpc2 out na no no pfet_03v3 w=11.1803u l=4.4721u m=12"),
 ("Xmpref nb nb vdd vdd pfet_03v3 w=11.1803u l=2.2361u m=6","Xmpref nb nb vdd vdd pfet_03v3 w=11.1803u l=2.2361u m=3"),
 ("Xmpout no nb vdd vdd pfet_03v3 w=11.1803u l=2.2361u m=6","Xmpout no nb vdd vdd pfet_03v3 w=11.1803u l=2.2361u m=3")]
V={'y_in11':BM()+inm(11),'y_in9':BM()+inm(9),'y_in7':BM()+inm(7),
 'y_cl3':BM()+CL(3),'y_cl5':BM()+CL(5),'y_in11cl2':BM()+inm(11)+CL(2),
 'y_in9cl2':BM()+inm(9)+CL(2),'y_clamp2':BM()+clamp(2),'y_clamp5':BM()+clamp(5),
 'y_brsw15':BM()+brsw(1.5),'y_bias16':BM(16,13.82),'y_bias16in11':BM(16,13.82)+inm(11),
 'y_mirhalf':BM()+MIRHALF,'y_in9clamp5':BM()+inm(9)+clamp(5),
 'y_in11clamp5cl15':BM()+inm(11)+clamp(5)+CL(1.5)}
for name,subs in V.items():
 for corner in ['tt27','ss105']:
  make(f"{name}_{corner}",f"ac_core125_{corner}_fnoicor1.spice",subs)
print(len(V)*2,"decks")
