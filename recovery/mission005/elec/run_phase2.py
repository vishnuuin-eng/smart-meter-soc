#!/usr/bin/env python3
"""Phase2 (9 decks, cumulative 128+9=137/150):
1) Reparse startup .dat offline (0 decks): first run_qual.py wrdata parser was
   shifted by one vector (time itself is first wrdata vector); decks/circuits
   were correct, only column indexing was wrong. Fixed in run_qual.py too.
2) Resistor-fed ref+gen supply sensitivity (6 decks): Rref/Rgen sized for
   100uA at tt/3.3V, so VDD/corner/T move Iref AND Igen for real (PVT matrix
   used ideal sources, hence VDD-invariant by construction).
3) Igen cliff refinement (3 decks): 85/90u tt, 90u ff/-40C.
"""
import json, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_qual.py")).read()
exec(src.split("PVT_V =")[0])  # run/dev/circuit/op_deck/parse/metrics/B (fresh counter)
res = json.load(open(f"{ROOT}/results.json"))
prev = res["budget"]["invocations"]
B["invocations"] = prev; B["op_points"] = res["budget"]["op_points"]
B["tran_decks"] = res["budget"]["tran_decks"]; B["log"] = res["budget"]["log"]
RREF, RGEN = res["startup_Rref_ohm"], res["startup_Rgen_ohm"]

# --- 1) startup reparse (no decks) ---
START_META = {  # name: (corner,temp,vdd,ramp_us,cload_pF,resistor_fed)
 "ramp0p1u_tt_C1p": ("typical",27,3.3,0.1,1,False), "ramp1u_tt_C1p": ("typical",27,3.3,1,1,False),
 "ramp10u_tt_C1p": ("typical",27,3.3,10,1,False), "ramp100u_tt_C1p": ("typical",27,3.3,100,1,False),
 "ramp1u_tt_C10p": ("typical",27,3.3,1,10,False), "ramp1u_ss_T-40_C1p": ("ss",-40,3.3,1,1,False),
 "ramp1u_ff_T125_C1p": ("ff",125,3.3,1,1,False),
 "ramp10u_ss_T125_V3p0_C1p": ("ss",125,3.0,10,1,False),
 "Rfed_ramp1u_tt_C1p": ("typical",27,3.3,1,1,True),
 "Rfed_ramp10u_ss_T125_V3p0_C1p": ("ss",125,3.0,10,1,True)}
for name,(corner,temp,vdd,tr_us,cl,rfed) in START_META.items():
    rows=[]
    for line in open(f"{ROOT}/logs/start_{name}.dat"):
        f=[float(x) for x in line.split()]
        assert len(f)==16, (name,len(f))
        rows.append([f[0],f[3],f[5],f[7],f[9],f[11],f[13],f[15]])  # t vdd vb top midr mido out i
    tail=rows[int(len(rows)*0.9):]; i_final=st.mean(r[7] for r in tail)
    i_peak=max(r[7] for r in rows)
    def settle(band):
        bad=[r[0] for r in rows if abs(r[7]-i_final)>band*abs(i_final)]
        return (max(bad) if bad else 0.0)*1e6
    m=dict(corner=corner,temp_C=temp,vdd=vdd,ramp_us=tr_us,cload_pF=cl,resistor_fed=rfed,
           npts=len(rows),iout_final_uA=i_final*1e6,err_final_pct=(i_final/400e-6-1)*100,
           iout_peak_uA=i_peak*1e6,overshoot_vs_final_pct=(i_peak/i_final-1)*100,
           iout_min_after_ramp_uA=min(r[7] for r in rows if r[0]>=tr_us*1e-6)*1e6,
           settle_2pct_us=settle(0.02),settle_1pct_us=settle(0.01),
           vb_final_V=st.mean(r[2] for r in tail),vb_peak_V=max(r[2] for r in rows),
           vtop_final_V=st.mean(r[3] for r in tail),vtop_peak_V=max(r[3] for r in rows),
           vout_final_V=st.mean(r[6] for r in tail),vout_peak_V=max(r[6] for r in rows),
           latched_zero=bool(abs(i_final)<40e-6),
           note="reparsed offline phase2; original parser column shift preserved in git-less log run_qual_stdout.txt")
    res["startup"][name]=m
    print(f"START {name}: Ifin={m['iout_final_uA']:.1f}uA err={m['err_final_pct']:+.2f}% "
          f"Ipk={m['iout_peak_uA']:.1f} ov={m['overshoot_vs_final_pct']:+.2f}% "
          f"settle2%={m['settle_2pct_us']:.2f}us settle1%={m['settle_1pct_us']:.2f}us "
          f"Vb_fin/pk={m['vb_final_V']:.3f}/{m['vb_peak_V']:.3f} Vout_fin={m['vout_final_V']:.3f} latch0={m['latched_zero']}")

# --- 2) resistor-fed supply sensitivity ---
PVT_V=[0.1,0.2,0.25,0.3,0.35,0.4,0.45,0.5,0.6,0.8,1.0,1.2,1.4,1.6,1.625,1.65,1.675,1.7,1.9,2.0,2.5]
def rfed_deck(corner,temp,vdd):
    s=["mission005_rfed",f".include {PDK}/design.ngspice",".options numdgt=10 abstol=1e-13",
       f".lib {PDK}/sm141064.ngspice {corner}",f".options temp={temp}",
       f"Vdd vdd 0 {vdd}",f"Rref vdd top {RREF:.1f}",f"Rgen vdd vb {RGEN:.1f}"]
    s+=circuit(); s+=[f"Vout out 0 {PVT_V[0]}",".control"]
    for v in PVT_V:
        s+=[f"alter Vout = {v}","op",f"echo PT {v}",f"print {PRINT}"]
    return "\n".join(s+[".endc",".end"])+"\n"
res["rfed_supply"]={}
for corner,temp,vdd in [("typical",27,3.0),("typical",27,3.6),("ss",125,3.0),
                        ("ff",-40,3.6),("ss",-40,3.0),("ff",125,3.6)]:
    key=f"{corner}_T{temp}_V{vdd}"
    pts=parse(run(f"rfed_{key}",rfed_deck(corner,temp,vdd),len(PVT_V)))
    m=metrics(pts)
    iref=(vdd-m["vtop_V"])/RREF; igen=(vdd-m["vb_V"])/RGEN
    m.update(corner=corner,temp_C=temp,vdd=vdd,Rref_ohm=RREF,Rgen_ohm=RGEN,
             iref_actual_uA=iref*1e6,igen_actual_uA=igen*1e6,
             ratio_err_pct=(m["iout_uA"]/(4*iref*1e6)-1)*100)
    res["rfed_supply"][key]=m
    print(f"RFED {key}: Iref={iref*1e6:.1f}u Igen={igen*1e6:.1f}u Iout={m['iout_uA']:.1f}u "
          f"err_vs400={m['err_pct']:+.2f}% ratio_err={m['ratio_err_pct']:+.3f}% Rout={m['Rout_kohm']:.0f}k "
          f"Vov={m['vov_bottom_mV']:.0f}/{m['vov_cas_mV']:.0f} comp98={m['compliance_98pct_V']:.3f}")

# --- 3) Igen cliff refinement ---
for ig,corner,temp in [(85,"typical",27),(90,"typical",27),(90,"ff",-40)]:
    key=f"Igen{ig}u_{corner}_T{temp}"
    pts=parse(run(f"igen_{key}",op_deck(corner,temp,3.3,PVT_V,igen=ig*1e-6),len(PVT_V)))
    m=metrics(pts); m.update(igen_uA=ig,corner=corner,temp_C=temp)
    res["igen_sens"][key]=m
    print(f"IGEN {key}: Vb={m['vb_V']:.3f} err={m['err_pct']:+.3f}% Rout={m['Rout_kohm']:.0f}k "
          f"Vov={m['vov_bottom_mV']:.0f}/{m['vov_cas_mV']:.0f} comp98={m['compliance_98pct_V']:.3f} pass={m['pass']} {m['fail_reasons']}")

res["budget"]=B
res["summary"]["decks_used"]=B["invocations"]; res["summary"]["op_points"]=B["op_points"]
res["summary"]["igen_Rout_kohm"]={k:v["Rout_kohm"] for k,v in res["igen_sens"].items()}
res["summary"]["startup_latched_any"]=any(v.get("latched_zero") for v in res["startup"].values())
res["summary"]["startup_overshoot_max_pct"]=max(v["overshoot_vs_final_pct"] for v in res["startup"].values())
json.dump(res,open(f"{ROOT}/results.json","w"),indent=1)
json.dump(res["summary"],open(f"{ROOT}/summary.json","w"),indent=1)
print(f"DECKS cumulative {B['invocations']}/{CAP} (phase2 added {B['invocations']-prev})")
