import run045_stack as ST, run045 as S, run045_bias as RB
# final: cand e1 + ccnd + chopvdd + Cnb1p + resistor combo_x4w1 + Rnb diode-stack L2, shared x3
def bias_mods(corner):
    return ST.bias_mods(corner)[:-1]+[
      ("Rnb nb_cascn nxb 90k","Xdnb1 nb_cascn nb_cascn nxb vss nfet_03v3 w=10u l=2u m=1 par=1"),
      ("Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1","Xdnb2 nxb nxb 0 0 nfet_03v3 w=10u l=2u m=1 par=1")]
decks={}
for corner in ("ss105","ssm40","tt27","ff105","ffm40"):
    for shared in (False,True):
        name=f"final{'3' if shared else '1'}"
        S.VARIANTS[name]=dict(mods=S.both(S.IN1,S.IN2,m=14,l=1.1)+S.sw_mods(6,9),
            extra="Ccc out ncc 2p\nRcc ncc nd2c 2k",bias_mods=bias_mods(corner),note=name,chopvdd_fix=True)
        for kind in ("psrr","ac"):
            n=f"{kind}_{name}_{corner}"; t=S.build(name,corner,kind)
            if shared:
                extra=("Vin2 inp2 0 DC 1.65\nVin3 inp3 0 DC 1.65\n"
                  "Xota2 inp2 out2 out2 vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c2 nd2c2 ota_fcmid_chop\n"
                  "Xota3 inp3 out3 out3 vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c3 nd2c3 ota_fcmid_chop\n"
                  "Cl2 out2 0 3p\nCl3 out3 0 3p\nCcc2 out2 ncc2 2p\nRcc2 ncc2 nd2c2 2k\nCcc3 out3 ncc3 2p\nRcc3 ncc3 nd2c3 2k\n")
                t=t.replace("Cl out 0 3p\n","Cl out 0 3p\n"+extra,1)
            decks[n]=t
bad=S.run_decks(decks); out=dict(bad=bad,corners={})
for corner in ("ss105","ssm40","tt27","ff105","ffm40"):
    row={}
    for name in ("final1","final3"):
        row[name]=RB.psrr_ac(f"psrr_{name}_{corner}",f"ac_{name}_{corner}")
    out["corners"][corner]=row; print(corner,row,flush=True)
S.save("results_finalstack.json",out); print("DONE")
