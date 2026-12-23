#!/usr/bin/env python3
"""AUTONOMY014 physical/system: recompute AFE ledger (clamp+PGA-WL2 now booked),
geometry model checks, parse fresh Magic/netgen logs if present, validate
METRICS + blocker register + cross-repo contract v2. Honest TOOL_BLOCKED for
foundry DRC. No fit/production claim."""
import json, pathlib, re, sys
HERE=pathlib.Path(__file__).parent; sys.path.insert(0,str(HERE))
ROWS={"bandgap_ref_shared_U":(75.,75.,75.),"bias_gen_shared_E":(2.,11.,20.),
"decap_shared_E":(18.,24.,30.),"int1_cap_x3_M":(72.072,)*3,"int2_cap_x3_E":(18.,27.,36.),
"ota_x6_E":(56.490,73.437,90.384),"comparator_x3_U":(10.,15.,20.),"switches_ls_x3_E":(10.,20.,30.)}
ROUTING=(0.20,0.25,0.30); PGA1=16.0; CHOP3=14.316; CHOP6=28.257; MULT=3.25
CLAMP_K=round(20*MULT*3*1.25/1000,3)          # 0.244 diode-stack x3 [E]
PGA_WL2_K=round(468*MULT/1000,3)               # 1.521 gate-area basis [E]; footprint floor 0.468
def frame(w,h): return {"keepout_k":round(w*h/1000,3),"usable_k":round(w*(h-20)/1000,3),"reserve90_k":round(.9*w*h/1000,3)}
def compute():
    tot={}
    for i,n in enumerate(("low","nominal","high")):
        s=sum(v[i] for v in ROWS.values()); tot[n]={"subtotal_k":round(s,3),"total_k":round(s*(1+ROUTING[i]),3)}
    nom=tot["nominal"]["total_k"]
    scen={"baseline_pga1":round(nom+PGA1,3),
      "chop_x3_pga1_013":round(nom+PGA1+CHOP3,3),
      "headline_014_chop3_clamp_pgaWL2":round(nom+PGA1+CHOP3+CLAMP_K+PGA_WL2_K,3),
      "headline_014_footprint_floor":round(nom+PGA1+CHOP3+CLAMP_K+0.468,3),
      "chop_x6_variant":round(nom+PGA1+CHOP6+CLAMP_K+PGA_WL2_K,3),
      "pga3_variant":round(nom+3*PGA1+CHOP3+CLAMP_K+PGA_WL2_K,3)}
    frames={f"{n}_1650x{h}":frame(1650,h) for n,h in
      [("A",200),("B",250),("C",275),("Cplus",290),("Cplus",300),("D",320)]}
    # fix duplicate Cplus key
    frames={"A_1650x200":frame(1650,200),"B_1650x250":frame(1650,250),"C_1650x275":frame(1650,275),
            "Cplus_1650x290":frame(1650,290),"Cplus_1650x300":frame(1650,300),"D_1650x320":frame(1650,320)}
    margins={s:{f:{k:round(fr[k]-t,3) for k in fr} for f,fr in frames.items()} for s,t in scen.items()}
    parity={s:{"usable_h_um":round(t*1000/1650+20,1),"reserve90_h_um":round(t*1000/(.9*1650),1)} for s,t in scen.items()}
    # geometry model (fresh gen_tworow run in geometry/)
    geo={"status":"NOT_RUN"}
    mp=HERE/"geometry/model_2row.json"
    if mp.exists():
        m=json.loads(mp.read_text()); b=m["bbox_um"]
        geo={"status":"MODEL_GENERATED","cell":m["cell"],"counts":m["counts"],"pitch_um":m["pitch_um"],
             "bbox_um":b,"bbox_area_um2":round((b[2]-b[0])*(b[3]-b[1]),1),
             "n_rects":len(m["rects"]),"centroids":m["centroids"],
             "centroid_spread_um":{k:round(abs(v["cx"]-52.3),6) for k,v in m["centroids"].items()}}
    # fresh tool logs
    tools={"magic":{"path":"~/workspace/tools/magic/bin/magic","status":"NOT_RUN"},
           "netgen":{"path":"~/workspace/tools/pnr-venv/bin/netgen","status":"NOT_RUN"},
           "klayout_foundry":{"status":"TOOL_BLOCKED","reason":"0.28.16 vs deck >=0.30.x class; crashes mission003-008; install owner-gated, not performed"}}
    ml=HERE/"geometry/magic_run.log"
    if ml.exists():
        t=ml.read_text(errors="ignore")
        tools["magic"]={"status":"RAN","drc_done_markers":t.count("DRC_DONE"),"drc_errors":[int(x) for x in re.findall(r"Total DRC errors found: (\d+)",t)],"done":("2row DONE" in t),
          "drc_count_lines":[l.strip() for l in t.splitlines() if "drc" in l.lower() and ("count" in l.lower() or "error" in l.lower())][:10],
          "log_tail":t.splitlines()[-5:]}
    nl=HERE/"geometry/netgen_lvs.log"
    if nl.exists():
        t=nl.read_text(errors="ignore")
        tools["netgen"]={"status":"RAN","match":bool(re.search(r"Circuits match uniquely|match uniquely",t)),
          "mismatch":bool(re.search(r"mismatch|do not match",t,re.I)),
          "tail":[l for l in t.splitlines() if l.strip()][-8:]}
    return {"ledger_totals":tot,"booked_014_k":{"clamp_x3":CLAMP_K,"pga_wl2_gate_basis":PGA_WL2_K},
      "scenarios_k":scen,"frames":frames,"margins_k":margins,"parity_height_um":parity,
      "geometry":geo,"tools":tools,
      "verdict":"AFE fit FAIL at A and C; Cplus290 reserve90 margin thin-positive arithmetic only, no fit claim (undrawn bandgap/comparator/OTA/driver, foundry TOOL_BLOCKED)"}
def validate(m,c,b):
    e=[]
    def chk(x,msg):
        if not x: e.append(msg)
    chk(b["counts"]=={"open_parents":12,"retired_parents":0,"new_parents":0},"blocker counts")
    chk(len(b["parents"])==12 and all(p["status"]!="RETIRED" for p in b["parents"]),"12 parents open")
    chk(m["cpa"]=="UNKNOWN" and m["production_approved"] is False,"CPA/production honesty")
    chk(m["afe"]["fit_claim"] is False,"no fit claim")
    h=c["scenarios_k"]["headline_014_chop3_clamp_pgaWL2"]
    chk(abs(m["afe"]["headline_014_k"]-h)<0.002,"headline mismatch")
    chk(abs(m["afe"]["optionC_usable_margin_k"]-c["margins_k"]["headline_014_chop3_clamp_pgaWL2"]["C_1650x275"]["usable_k"])<0.002,"C margin mismatch")
    chk(c["margins_k"]["headline_014_chop3_clamp_pgaWL2"]["C_1650x275"]["usable_k"]<0,"C must FAIL")
    chk(c["tools"]["klayout_foundry"]["status"]=="TOOL_BLOCKED","foundry blocked")
    chk(m["sprint"]=={"roadmap_sprints":18,"active":12,"sprint13_started":False,"mvp":"SMIC180 two-stage op-amp"},"sprint alignment")
    return e
if __name__=="__main__":
    c=compute(); (HERE/"results.json").write_text(json.dumps(c,indent=1)+"\n")
    m=json.loads((HERE/"METRICS.json").read_text()); b=json.loads((HERE/"BLOCKER_REGISTER.json").read_text())
    errs=validate(m,c,b); print(json.dumps({k:c[k] for k in ("scenarios_k","parity_height_um","geometry","tools")},indent=1)[:4000])
    print("VALIDATION:","PASS" if not errs else f"FAIL {errs}"); raise SystemExit(1 if errs else 0)
