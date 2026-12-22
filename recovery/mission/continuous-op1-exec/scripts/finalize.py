import json,hashlib,csv,io
devs=json.load(open("/tmp/op1_devs.json"))
mos={k:v for k,v in devs.items() if k.startswith("m.")}
assert len(mos)==19, len(mos)
rows=[]
for name in sorted(mos):
    x=mos[name]
    rows.append({"device":name,"model":x["model"],"w_um":x["w"]*1e6,"l_um":x["l"]*1e6,"m":int(x["m"]),
      "id_uA":x["id"]*1e6,"vgs_V_mag":x["vgs"],"vds_V_mag":x["vds"],"vth_V_mag":x["vth"],
      "vdsat_V":x["vdsat"],"gm_mS":x["gm"]*1e3,"gds_uS":x["gds"]*1e6,
      "sat_margin_V":x["vds"]-x["vdsat"]})
# KCL checks
g=lambda n: mos[n]["id"]
checks={
 "tail_vs_inputs_uA":[g("m.xota.xmtail.m0")*1e6,(g("m.xota.xmp1.m0")+g("m.xota.xmp2.m0"))*1e6],
 "fold1_vs_in1_nc1_uA":[g("m.xota.xmnf1.m0")*1e6,(g("m.xota.xmp1.m0")+g("m.xota.xmnc1.m0"))*1e6],
 "all_sat_margin_positive":all(r["sat_margin_V"]>0 for r in rows),
 "min_sat_margin_V":min(r["sat_margin_V"] for r in rows)}
res={"op1":{"verdict":"PASS extraction","cap":1,"spent":1,"rc":0,
 "corner":"typical","temp_C":27,"vdd_V":3.3,"fnoicor":0,
 "tolerances":"ngspice-42 defaults (reltol=1e-3 abstol=1e-12 vntol=1e-6), diagnostic fence declared",
 "deck":"decks/op1_tt_t27_v33.spice",
 "deck_sha256":hashlib.sha256(open("decks/op1_tt_t27_v33.spice","rb").read()).hexdigest(),
 "source_deck":"continuous-policy-c-exec/decks/c1_typical_t27_f0.spice (circuit identical, noise->op+show all)",
 "sign_convention":"vgs/vds/vth printed by ngspice show as magnitudes for pfet (actual Vgs/Vds negative)",
 "nodes_V":{"out":1.65,"inp":1.65,"nb_cascn":1.458201,"pb_cascp":1.382960,"pb_fold":0.8977338,
   "pb_tail":2.122261,"xota.nt":2.620425,"xota.nd1":0.694834,"xota.nd2":0.6952021,
   "xota.na":1.380165,"xota.nb":2.302944,"xota.no":2.303134,"xbg.nx":0.81364,"xbg.px":2.304533},
 "i_vdd_uA":-149.807,"devices":rows,"checks":checks,
 "flags":["xbg.xmbncs vgs 0.6446 < vth 0.6577 (near/sub-threshold diode cascode bias device)"],
 "foundry_send":"NOT authorized, not sent; S1/OWNER_FILL separate",
 "phaseB147":"HOLD","adoption":"HOLD"}}
json.dump(res,open("results.json","w"),indent=1)
with open("op_table.csv","w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(checks)
