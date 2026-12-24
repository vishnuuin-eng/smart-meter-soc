import run045_d as D, run045 as S
def mk(mods,extra_sub=""):
    def f():
        t=D.orig_ota()
        for a,b in mods:
            assert a in t,a; t=t.replace(a,b)
        if extra_sub:
            t=t.replace(".ends ota_fcmid_chop",extra_sub+"\n.ends ota_fcmid_chop")
        return t
    return f
cand=S.both(S.IN1,S.IN2,m=14,l=1.1)
dummy=("Xd1n g1 chop_b g1 vss nfet_03v3 w=3u l=0.5u m=1 par=1\n"
       "Xd1p g1 chop g1 vdd pfet_03v3 w=3u l=0.5u m=1 par=1\n"
       "Xd2n g2 chop_b g2 vss nfet_03v3 w=3u l=0.5u m=1 par=1\n"
       "Xd2p g2 chop g2 vdd pfet_03v3 w=3u l=0.5u m=1 par=1\n"
       "Xd3n nd1c chbr_b nd1c vss nfet_03v3 w=4.5u l=0.5u m=1 par=1\n"
       "Xd4n nd2c chbr_b nd2c vss nfet_03v3 w=4.5u l=0.5u m=1 par=1")
out={}
out["cand_swi6only"]=D.run_case("candswi6",mk(cand+S.sw_mods(6,None)),ccnd=True,corners=("ss105",),slew=False)
out["cand_sw4_6"]=D.run_case("candsw46",mk(cand+S.sw_mods(4,6)),ccnd=True,corners=("ss105",),slew=False)
out["cand_dummy"]=D.run_case("canddummy",mk(cand+S.sw_mods(6,9),dummy),ccnd=True,corners=("ss105",),slew=False)
S.save("results_d_mit.json",out); print("DMIT DONE")
