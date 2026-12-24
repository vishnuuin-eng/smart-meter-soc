"""Integrated stack: candidate e1 (in14L11 sw6/9 ccnd) + chop-driver-vdd +
shared bias x3 OTA + Cnb1p + resistor combo_x4w1. ss105/ssm40 PSRR/AC."""
import pathlib, sys, json
B=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
sys.path.insert(0,str(B/"mission045_psrr"))
import run045 as S, run045_bias as RB
R=S.R; M45=S.M45
scale={"ss":0.8125,"tt":0.975341796875,"ff":1.219482421875}
def bias_mods(corner):
    return [("Cnb nb_cascn 0 10.0p","Cnb nb_cascn 0 1p"),
      (f"XRset vx vss vdd ppolyf_u r_length={6785.7*scale[corner[:2]]:.1f}u r_width=2u",
       f"XRset vx vss vdd ppolyf_u r_length={6785.7*scale[corner[:2]]/8:.1f}u r_width=1u"),
      ("Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=16 par=16",
       "Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=4 par=4"),
      ("XRbias vdd nbias_r vss ppolyf_u_1k r_length=5600u r_width=2u",
       "XRbias vdd nbias_r vss ppolyf_u_1k r_length=700u r_width=1u"),
      ("Xnbias_diode nbias nbias vss vss nfet_03v3 w=2.2u l=7.9u m=2 par=2",
       "Xnbias_diode nbias nbias vss vss nfet_03v3 w=2.2u l=7.9u m=8 par=8"),
      ("Xmn_tail nt nbias vss vss nfet_03v3 w=5u l=2u m=1 par=1",
       "Xmn_tail nt nbias vss vss nfet_03v3 w=20u l=2u m=1 par=1"),
      ("Rnb nb_cascn nxb 90k","XRnb nb_cascn nxb vss ppolyf_u_3k r_length=30u r_width=1u")]
decks={}
for corner in ("ss105","ssm40","tt27","ff105"):
    for shared in (False,True):
        name=f"stack{'3' if shared else '1'}"
        S.VARIANTS[name]=dict(mods=S.both(S.IN1,S.IN2,m=14,l=1.1)+S.sw_mods(6,9),
            extra="Ccc out ncc 2p\nRcc ncc nd2c 2k",bias_mods=bias_mods(corner),
            note=name,chopvdd_fix=True)
        for kind in ("psrr","ac"):
            n=f"{kind}_{name}_{corner}"; t=S.build(name,corner,kind)
            if shared:
                extra=("Vin2 inp2 0 DC 1.65\nVin3 inp3 0 DC 1.65\n"
                  "Xota2 inp2 out2 out2 vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c2 nd2c2 ota_fcmid_chop\n"
                  "Xota3 inp3 out3 out3 vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c3 nd2c3 ota_fcmid_chop\n"
                  "Cl2 out2 0 3p\nCl3 out3 0 3p\n"
                  "Ccc2 out2 ncc2 2p\nRcc2 ncc2 nd2c2 2k\nCcc3 out3 ncc3 2p\nRcc3 ncc3 nd2c3 2k\n")
                t=t.replace("Cl out 0 3p\n","Cl out 0 3p\n"+extra,1)
            decks[n]=t
bad=S.run_decks(decks); out=dict(bad=bad,corners={})
for corner in ("ss105","ssm40","tt27","ff105"):
    row={}
    for name in ("stack1","stack3"):
        row[name]=RB.psrr_ac(f"psrr_{name}_{corner}",f"ac_{name}_{corner}")
    out["corners"][corner]=row; print(corner,row,flush=True)
S.save("results_stack.json",out)
print("DONE")
