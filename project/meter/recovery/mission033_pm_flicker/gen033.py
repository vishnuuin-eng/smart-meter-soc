import pathlib, re
BASE=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
OUT=BASE/"mission033_pm_flicker"
src=(BASE/"mission030_sim/decks/ac_core125_ss105_fnoicor1.spice").read_text()
src_clean=(BASE/"mission030_sim/decks/ac_clean029_ss105_fnoicor1.spice").read_text()

def make(name, txt, subs):
    t=txt
    for a,b in subs:
        assert a in t, (name,a)
        t=t.replace(a,b,1)
    t=t.replace("acn_core125_ss105_fnoicor1",name).replace("acn_clean029_ss105_fnoicor1",name)
    t=re.sub(r"write \S+", f"write {OUT}/raw/{name}_ac.raw", t)
    # probe internal nodes too
    t=t.replace("v(out) v(inp)","v(out) v(inp) v(xota.na) v(xota.nd1c) v(xota.nd2c) v(xota.nb) v(xota.no) v(xota.nt)")
    (OUT/f"decks/{name}.spice").write_text(t)

V={
 "v0_base":[],
 "v1_biasmatch":[("Ipb pb_tail 0 12u","Ipb pb_tail 0 24u"),("Inb 0 pb_fold 12u","Inb 0 pb_fold 20.73u")],
 "v2_cl2p":[("Cl out 0 1p","Cl out 0 2p")],
 "v3_cl3p":[("Cl out 0 1p","Cl out 0 3p")],
 "v4_mirhalf":[("Xmpc1 na na nb nb pfet_03v3 w=11.1803u l=4.4721u m=24","Xmpc1 na na nb nb pfet_03v3 w=11.1803u l=4.4721u m=12"),
                ("Xmpc2 out na no no pfet_03v3 w=11.1803u l=4.4721u m=24","Xmpc2 out na no no pfet_03v3 w=11.1803u l=4.4721u m=12"),
                ("Xmpref nb nb vdd vdd pfet_03v3 w=11.1803u l=2.2361u m=6","Xmpref nb nb vdd vdd pfet_03v3 w=11.1803u l=2.2361u m=3"),
                ("Xmpout no nb vdd vdd pfet_03v3 w=11.1803u l=2.2361u m=6","Xmpout no nb vdd vdd pfet_03v3 w=11.1803u l=2.2361u m=3")],
 "v6_bias150":[("Ipb pb_tail 0 12u","Ipb pb_tail 0 18u"),("Inb 0 pb_fold 12u","Inb 0 pb_fold 18u")],
 "v7a_rnb30k":[("Rnb nb_cascn nx 45k","Rnb nb_cascn nx 30k")],
 "v7b_rnb68k":[("Rnb nb_cascn nx 45k","Rnb nb_cascn nx 68k")],
 "v8_inm9":[("Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m=13","Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=1.8u m=9"),
             ("Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m=13","Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=1.8u m=9")],
 "v9_ncasc8":[("Xmnc1 na nb_cascn nd1c nd1c nfet_03v3 w=11.1803u l=4.4721u m=4","Xmnc1 na nb_cascn nd1c nd1c nfet_03v3 w=11.1803u l=4.4721u m=8"),
               ("Xmnc2 out nb_cascn nd2c nd2c nfet_03v3 w=11.1803u l=4.4721u m=4","Xmnc2 out nb_cascn nd2c nd2c nfet_03v3 w=11.1803u l=4.4721u m=8")],
 "v10_fold6":[("Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=11.1803u l=8.8325u m=11","Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=11.1803u l=8.8325u m=6"),
               ("Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=11.1803u l=8.8325u m=11","Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=11.1803u l=8.8325u m=6")],
}
# fix par= to match m for changed devices (par is multiplicity alias in GF deck; keep consistent)
def fixpar(t):
    return re.sub(r"m=(\d+) par=\d+", r"m=\1 par=\1", t)
for name,subs in V.items():
    make(name, src, subs)
    p=OUT/f"decks/{name}.spice"; p.write_text(fixpar(p.read_text()))
# combos after seeing singles will be added later; clean baseline
make("v0_clean_base", src_clean, [])
print("decks:", sorted(x.name for x in (OUT/'decks').glob('*.spice')))
