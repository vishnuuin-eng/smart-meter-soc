import run045_stack as ST, run045 as S, run045_bias as RB
def base_mods(corner): return ST.bias_mods(corner)[:-1]  # cnb+resistors, ideal Rnb kept
RNB={
 "rnb_ppoly257":[("Rnb nb_cascn nxb 90k","XRnb nb_cascn nxb vss ppolyf_u r_length=257u r_width=1u")],
 "rnb_diode_L1":[("Rnb nb_cascn nxb 90k","Xdnb1 nb_cascn nb_cascn nxb vss nfet_03v3 w=10u l=1u m=1 par=1"),
                 ("Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1","Xdnb2 nxb nxb 0 0 nfet_03v3 w=10u l=1u m=1 par=1")],
 "rnb_diode_L2":[("Rnb nb_cascn nxb 90k","Xdnb1 nb_cascn nb_cascn nxb vss nfet_03v3 w=10u l=2u m=1 par=1"),
                 ("Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1","Xdnb2 nxb nxb 0 0 nfet_03v3 w=10u l=2u m=1 par=1")],
 "rnb_lowR":[("Rnb nb_cascn nxb 90k","XRnb nb_cascn nxb vss ppolyf_u r_length=64u r_width=1u"),
             ("Xsrcnb nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
              "Xsrcnb nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=4 par=4"),
             ("Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1",
              "Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=4 par=4")],
}
decks={}
for name,rm in RNB.items():
    for corner in ("ss105","ssm40","tt27","ff105"):
        S.VARIANTS[name]=dict(mods=S.both(S.IN1,S.IN2,m=14,l=1.1)+S.sw_mods(6,9),
            extra="Ccc out ncc 2p\nRcc ncc nd2c 2k",bias_mods=base_mods(corner)+rm,note=name,chopvdd_fix=True)
        for kind in ("psrr","ac"):
            n=f"{kind}_{name}_{corner}"; decks[n]=S.build(name,corner,kind)
bad=S.run_decks(decks); out=dict(bad=bad)
for name in RNB:
    for corner in ("ss105","ssm40","tt27","ff105"):
        r=RB.psrr_ac(f"psrr_{name}_{corner}",f"ac_{name}_{corner}")
        out[f"{name}_{corner}"]=r; print(name,corner,r,flush=True)
S.save("results_rnb.json",out)
