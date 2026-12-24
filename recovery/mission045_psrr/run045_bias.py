"""Mission045 bias fit: Cnb sweep/MOS cap, resistor redesign OP, shared bias 3-OTA, area calc."""
import pathlib, json, math, re, sys
import numpy as np
B=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
sys.path.insert(0,str(B/"mission045_psrr"))
import run045 as S
R=S.R; CORN=R.CORN; M45=S.M45

def eval_decks(decks, parse):
    bad=S.run_decks(decks); out=dict(bad=bad)
    for n in decks: out[n]=parse(n)
    return out

def psrr_ac(name_psrr, name_ac):
    dd=R.parse_raw(M45/"raw"/f"{name_psrr}.raw"); f=dd["frequency"].real
    y=-20*np.log10(np.abs(dd["v(out)"]/dd["v(vdd)"]))
    v=S.M44.logv(M45,name_psrr)
    return dict(psrr_dB={f"{fq:g}Hz":round(R.at_freq(f,y,fq),1) for fq in (500,100000,409600,1e6)},
                ac=S.ac_metrics(name_ac), idd_mA=round(-v["i(vdd)"]*1000,4), vout=round(v["v(out)"],4),
                nb_cascn_V=round(v["v(nb_cascn)"],4))

def phase_cnb():
    # base OTA (044 sizes) to isolate Cnb; also candidate c1 sizes later if needed
    variants={}
    for c in ("10p","5p","2p","1p","0.5p","0.1p"):
        variants[f"cnb{c}"]=[("Cnb nb_cascn 0 10.0p",f"Cnb nb_cascn 0 {c}")]
    variants["cnb_none"]=[("Cnb nb_cascn 0 10.0p","* Cnb removed")]
    # MOS cap: pfet gate=nb_cascn s/d/b=vdd, W x L=20 (area 1000/2000 um2)
    for w in (25,50,100):
        variants[f"cnb_mos{w}x20"]=[("Cnb nb_cascn 0 10.0p",
            f"Xcnb vdd nb_cascn vdd vdd pfet_03v3 w={w}u l=20u m=1 par=1")]
    # local decoupling pb_tail-vdd MOS / ideal cap (per OTA)
    decks={}
    for name,bm in variants.items():
        for corner in ("ss105","ssm40"):
            for kind in ("psrr","ac"):
                n=f"{kind}_{name}_{corner}"
                S.VARIANTS[name]=dict(mods=[],extra="",bias_mods=bm,note=name)
                decks[n]=S.build(name,corner,kind)
        n=f"noise_{name}_ss105"; decks[n]=S.build(name,"ss105","noise")
    bad=S.run_decks(decks); out=dict(bad=bad,variants={})
    for name in variants:
        row={}
        for corner in ("ss105","ssm40"):
            row[corner]=psrr_ac(f"psrr_{name}_{corner}",f"ac_{name}_{corner}")
        dn=R.parse_raw(M45/"raw"/f"noise_{name}_ss105.raw"); fx=dn["frequency"].real
        psd=np.abs(dn["inoise_spectrum"])**2
        row["noise_ss105"]=dict(
            inoise_nV={f"{fq:g}Hz":round(float(np.sqrt(np.exp(np.interp(np.log(fq),np.log(fx),np.log(psd))))*1e9),2)
                       for fq in (100,10000,409600)})
        out["variants"][name]=row
        print(name,{c:(row[c]["psrr_dB"]["409600Hz"],row[c]["ac"]["pm_deg"],row[c]["ac"]["ugb_MHz"]) for c in ("ss105","ssm40")},
              row["noise_ss105"],flush=True)
    S.save("results_cnb.json",out); return out

def phase_res():
    """OP only: resistor redesigns. Deck = psrr deck (AC harmless) parse OP log nodes.
    Rset base lengths by corner scale: tt6618.4 ss5513.4 ff8275.5 (w2 ppolyf_u 350ohm/sq)
    Rbias 5600 w2 ppolyf_u_1k. Variants modify gen subckt lines."""
    scale={"ss":0.8125,"tt":0.975341796875,"ff":1.219482421875}
    def rset_line(corner):
        return f"XRset vx vss vdd ppolyf_u r_length={6785.7*scale[corner[:2]]:.1f}u r_width=2u"
    variants={}
    variants["res_base"]=lambda c:[]
    variants["res_rset3k_w1"]=lambda c:[(rset_line(c),
        f"XRset vx vss vdd ppolyf_u_3k r_length={6785.7*scale[c[:2]]*350/3000/2:.1f}u r_width=1u")]
    variants["res_rsetx4"]=lambda c:[(rset_line(c),
        f"XRset vx vss vdd ppolyf_u r_length={6785.7*scale[c[:2]]/4:.1f}u r_width=2u"),
        ("Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=16 par=16",
         "Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=4 par=4")]
    variants["res_rsetx4_w1"]=lambda c:[(rset_line(c),
        f"XRset vx vss vdd ppolyf_u r_length={6785.7*scale[c[:2]]/8:.1f}u r_width=1u"),
        ("Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=16 par=16",
         "Xmp_out nb_trim_i pb_mir vdd vdd pfet_03v3 w=0.6u l=6u m=4 par=4")]
    variants["res_rbias3k_w1"]=lambda c:[("XRbias vdd nbias_r vss ppolyf_u_1k r_length=5600u r_width=2u",
        "XRbias vdd nbias_r vss ppolyf_u_3k r_length=933.3u r_width=1u")]
    variants["res_rbiasx4_w1"]=lambda c:[("XRbias vdd nbias_r vss ppolyf_u_1k r_length=5600u r_width=2u",
        "XRbias vdd nbias_r vss ppolyf_u_1k r_length=700u r_width=1u"),
        ("Xnbias_diode nbias nbias vss vss nfet_03v3 w=2.2u l=7.9u m=2 par=2",
         "Xnbias_diode nbias nbias vss vss nfet_03v3 w=2.2u l=7.9u m=8 par=8"),
        ("Xmn_tail nt nbias vss vss nfet_03v3 w=5u l=2u m=1 par=1",
         "Xmn_tail nt nbias vss vss nfet_03v3 w=20u l=2u m=1 par=1")]
    variants["res_combo_x4w1"]=lambda c:variants["res_rsetx4_w1"](c)+variants["res_rbiasx4_w1"](c)
    variants["res_combo_3k"]=lambda c:variants["res_rset3k_w1"](c)+variants["res_rbias3k_w1"](c)
    corners=("ss105","ssm40","tt27","ff105","ffm40")
    decks={}
    for name,fn in variants.items():
        for corner in corners:
            S.VARIANTS[name]=dict(mods=[],extra="",bias_mods=fn(corner),note=name)
            decks[f"psrr_{name}_{corner}"]=S.build(name,corner,"psrr")
    bad=S.run_decks(decks); out=dict(bad=bad,variants={})
    for name in variants:
        row={}
        for corner in corners:
            v=S.M44.logv(M45,f"psrr_{name}_{corner}")
            dd=R.parse_raw(M45/"raw"/f"psrr_{name}_{corner}.raw"); f=dd["frequency"].real
            y=-20*np.log10(np.abs(dd["v(out)"]/dd["v(vdd)"]))
            row[corner]=dict(idd_mA=round(-v["i(vdd)"]*1000,4),vout=round(v["v(out)"],4),
                nb_trim_i_V=round(v["v(nb_trim_i)"],4),pb_trim_p_V=round(v["v(pb_trim_p)"],4),
                psrr_fchop_dB=round(R.at_freq(f,y,409600),1))
        out["variants"][name]=row; print(name,row,flush=True)
    S.save("results_resistors.json",out); return out

def phase_shared():
    """3 OTAs sharing one bias/trim-gen (pb_tail/pb_fold/nb_cascn/pb_trim_p/nb_trim_i),
    trim DAC only on OTA1 (others nd nodes untrimmed), same chop. PSRR/AC OTA1."""
    decks={}
    for corner in ("ss105","ssm40"):
        for kind in ("psrr","ac"):
            n=f"{kind}_shared3_{corner}"
            S.VARIANTS["shared3"]=dict(mods=[],extra="",bias_mods=[],note="3 OTA shared bias")
            t=S.build("shared3",corner,kind)
            extra=("Vin2 inp2 0 DC 1.65\nVin3 inp3 0 DC 1.65\n"
                   "Xota2 inp2 out2 out2 vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c2 nd2c2 ota_fcmid_chop\n"
                   "Xota3 inp3 out3 out3 vdd 0 pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c3 nd2c3 ota_fcmid_chop\n"
                   "Cl2 out2 0 3p\nCl3 out3 0 3p\n")
            t=t.replace("Cl out 0 3p\n","Cl out 0 3p\n"+extra,1)
            decks[n]=t
    bad=S.run_decks(decks); out=dict(bad=bad,corners={})
    for corner in ("ss105","ssm40"):
        out["corners"][corner]=psrr_ac(f"psrr_shared3_{corner}",f"ac_shared3_{corner}")
        print("shared3",corner,out["corners"][corner],flush=True)
    S.save("results_shared3.json",out); return out

def phase_area():
    """Area arithmetic. Pitch bracket w+0.6 (044 low) .. w+1.5 (044 high for w2: 2.6..3.5).
    Rset physical length = ff max (trim range) unless noted. Shared once per chip / 3ch."""
    def fp(length,w): return [round(length*(w+0.6)),round(length*(w+1.5))]
    Rset_nom=6785.7; Rset_ff=6785.7*1.219482421875
    a={}
    a["Rset_base_w2_ffmax"]=dict(length_um=round(Rset_ff),footprint_um2=fp(Rset_ff,2))
    a["Rbias_base_w2"]=dict(length_um=5600,footprint_um2=fp(5600,2))
    a["Rnb_90k_ppoly350_w1"]=dict(length_um=round(90000/350),footprint_um2=fp(90000/350,1))
    a["Rnb_90k_3k_w1"]=dict(length_um=30,footprint_um2=fp(30,1))
    a["Rset_x4_w1_ffmax"]=dict(length_um=round(Rset_ff/8),footprint_um2=fp(Rset_ff/8,1))
    a["Rbias_x4_w1"]=dict(length_um=700,footprint_um2=fp(700,1))
    a["Rset_3k_w1_ffmax"]=dict(length_um=round(Rset_ff*350/3000/2),footprint_um2=fp(Rset_ff*350/3000/2,1))
    a["Rbias_3k_w1"]=dict(length_um=933,footprint_um2=fp(933,1))
    for c in (10,5,2,1,0.5):
        a[f"Cnb_{c}pF_MIM2f"]=round(c*1000/2.0); a[f"Cnb_{c}pF_MIM1p5f"]=round(c*1000/1.5)
        a[f"Cnb_{c}pF_MOS4f_est"]=round(c*1000/4.0)
    # totals: shared bias block (resistors+Cnb) once, per-OTA amortised /3
    def tot(keys): return [sum(a[k]["footprint_um2"][i] for k in keys) for i in (0,1)]
    a["shared_base_Ronly"]=tot(["Rset_base_w2_ffmax","Rbias_base_w2","Rnb_90k_ppoly350_w1"])
    a["shared_combo_x4w1_Ronly"]=tot(["Rset_x4_w1_ffmax","Rbias_x4_w1","Rnb_90k_3k_w1"])
    a["shared_combo_3k_Ronly"]=tot(["Rset_3k_w1_ffmax","Rbias_3k_w1","Rnb_90k_3k_w1"])
    a["perOTA_amortised_x4w1_Ronly"]=[round(x/3) for x in a["shared_combo_x4w1_Ronly"]]
    a["keepout_um2"]=18690; a["core_seg_um2"]=15378
    a["note"]=("pitch w+0.6..w+1.5 bracket from 044 (w2 pitch2.6..3.5); serpentine turns/contacts/"
              "keepoff excluded; MOS cap density 4fF/um2 ESTIMATE to be replaced by simulated MOS cap; "
              "Rset length ff-max for trim range")
    print(json.dumps(a,indent=1)); S.save("results_area.json",a); return a

if __name__=="__main__":
    which=sys.argv[1:] or ["cnb","res","shared","area"]
    for w in which: globals()["phase_"+w]()
    print("DONE",which)
