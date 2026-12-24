"""Candidate D-nominal + slew vs base, using run040 D/slew decks via run044 monkeypatches.
Candidate: in14/L1.2, input TG w6, branch w9, ccnd cap out->nd2c 2p+2k (top-level in D deck:
nd2c is top node, out top node). Cnb 1p variant also."""
import pathlib, json, sys
B=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
sys.path.insert(0,str(B/"mission045_psrr"))
import run045 as S
R=S.R; M45=S.M45
for s in ("decks","logs","raw"): (M45/s).mkdir(parents=True,exist_ok=True)
R.M=M45
orig_ota=R.ota_sub; orig_bias=R.bias_and_trim

def cand_ota():
    t=orig_ota()
    mods=S.both(S.IN1,S.IN2,m=14,l=1.1)+S.sw_mods(6,9)
    for a,b in mods:
        assert a in t,a; t=t.replace(a,b)
    return t

def run_case(name, ota_fn, cnb=None, ccnd=False, corners=("ss105","ssm40","ff105"), slew=True):
    R.ota_sub=ota_fn
    if cnb:
        R.bias_and_trim=lambda corner,code,vdd_src=None,dis_src=None,bias_ramp=False: \
            orig_bias(corner,code,vdd_src=vdd_src,dis_src=dis_src,bias_ramp=bias_ramp).replace(
                "Cnb nb_cascn 0 10.0p",f"Cnb nb_cascn 0 {cnb}")
    else:
        R.bias_and_trim=orig_bias
    out=dict(bad=[])
    for corner in corners:
        names=[R.op_deck(corner)]
        # rename op deck to avoid cache collision across cases: op_deck writes op_<corner>
        import shutil
        shutil.copy(M45/"decks"/f"op_{corner}.spice", M45/"decks"/f"op_{name}_{corner}.spice")
        out["bad"]+=S.run_decks({f"op_{name}_{corner}":(M45/"decks"/f"op_{name}_{corner}.spice").read_text()
                                  .replace(str(M45)+"/raw/",str(M45)+"/raw/")}) if False else []
        # run op via ngspice directly through run_decks (raw not produced; log only -> force)
        # simpler: use R.run_one on renamed deck
        rc=R.run_one(f"op_{name}_{corner}")[1]
        if rc!=0: out["bad"].append((f"op_{name}_{corner}",rc))
        # gen_ic reads op_<corner> log: copy log
        shutil.copy(M45/"logs"/f"op_{name}_{corner}.log", M45/"logs"/f"op_{corner}.log")
        dname=R.d_deck(f"d_{name}_code0_{corner}",corner,0,gen_ic=R.gen_ic(corner))
        if ccnd:
            p=M45/"decks"/f"{dname}.spice"; t=p.read_text()
            extra="Cl out 0 3p\nCcc out ncc 2p\nRcc ncc nd2c 2k"
            if ccnd=="sym": extra+="\nCcc1 xota.na ncc1 2p\nRcc1 ncc1 nd1c 2k"
            t=t.replace("Cl out 0 3p",extra,1)
            p.write_text(t)
        rc=0 if (M45/"raw"/f"{dname}.raw").exists() else R.run_one(dname)[1]
        if rc!=0: out["bad"].append((dname,rc))
        out[corner]=R.D_of(dname)
        print("D",name,corner,out[corner],flush=True)
    if not slew:
        R.ota_sub=orig_ota; R.bias_and_trim=orig_bias; return out
    # slew ss105 (needs op log values; regenerate op ss105 for this case already in op_ss105.log if last=ff105 -> redo)
    R.op_deck("ss105"); R.run_one("op_ss105")
    sname=R.slew_deck("ss105")
    import shutil; shutil.copy(M45/"decks"/f"{sname}.spice",M45/"decks"/f"slew_{name}_ss105.spice")
    p=M45/"decks"/f"slew_{name}_ss105.spice"; t=p.read_text()
    t=t.replace("raw/slew_ss105.raw",f"raw/slew_{name}_ss105.raw")
    if ccnd:
        t=t.replace("Cl out 0 3p","Cl out 0 3p\nCcc out ncc 2p\nRcc ncc nd2c 2k",1)
    p.write_text(t)
    rc=R.run_one(f"slew_{name}_ss105")[1]
    if rc!=0: out["bad"].append((f"slew_{name}_ss105",rc))
    # slew parse from run041
    sys.path.insert(0,str(B/"mission041_schematic"))
    # avoid importing run041 (re-monkeypatches); inline parse
    import numpy as np
    d=R.parse_raw(M45/"raw"/f"slew_{name}_ss105.raw"); t,v=d["time"],d["v(out)"]
    def settle(t0,target,tol,t1):
        m=(t>=t0)&(t<t1); bad=t[m][np.abs(v[m]-target)>tol]
        return round(float((bad.max()-t0)*1e9),1) if len(bad) else 0.0
    out["slew_ss105"]=dict(settle_up_1pct_ns=settle(1.002e-6,2.05,0.008,3.9e-6),
        settle_up_01pct_ns=settle(1.002e-6,2.05,0.0008,3.9e-6),
        settle_dn_1pct_ns=settle(4.002e-6,1.25,0.008,7e-6),
        nd_max_V=round(float(max(np.max(d["v(xota.nd1a)"]),np.max(d["v(xota.nd2a)"]))),3))
    print("SLEW",name,out["slew_ss105"],flush=True)
    R.ota_sub=orig_ota; R.bias_and_trim=orig_bias
    return out

if __name__=="__main__":
    out={}
    out["base"]=run_case("base045",orig_ota)
    out["cand"]=run_case("cand045",cand_ota,ccnd=True)
    out["cand_cnb1p"]=run_case("candcnb1p",cand_ota,cnb="1p",ccnd=True)
    out["cand_cnbnone"]=run_case("candcnbnone",cand_ota,cnb="0.01p",ccnd=True)
    S.save("results_d_slew.json",out)
    print("DONE")

def decomp():
    def mk(mods):
        def f():
            t=orig_ota()
            for a,b in mods:
                assert a in t,a; t=t.replace(a,b)
            return t
        return f
    out={}
    out["cand_nocc"]=run_case("candnocc",cand_ota,ccnd=False,corners=("ss105",),slew=False)
    out["cand_symcc"]=run_case("candsymcc",cand_ota,ccnd="sym",corners=("ss105",),slew=False)
    out["sw_only"]=run_case("swonly",mk(S.sw_mods(6,9)),corners=("ss105",),slew=False)
    out["in14_only"]=run_case("in14only",mk(S.both(S.IN1,S.IN2,m=14,l=1.1)),corners=("ss105",),slew=False)
    S.save("results_d_decomp.json",out); print("DECOMP DONE")
