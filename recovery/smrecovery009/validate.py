import json,math,pathlib,sys
b=pathlib.Path(__file__).parent
errs=[]
doc=json.loads((b/"adc_budget.json").read_text())
for k in ["schema","units","assumptions","acceptance","rows"]:
 if k not in doc: errs.append(f"missing {k}")
tot=doc["acceptance"]["total_nd_max_20mV_uVrms"]; pm=doc["acceptance"]["pga_input_noise_max_uVrms"]
if abs(math.hypot(pm,3.25/8)-tot)>1e-9: errs.append("pga max inconsistent")
if math.hypot(0.69,3.25/8)<=tot: errs.append("0.69 should fail")
reg=json.loads((b/"BLOCKER_REGISTER.json").read_text()) if (b/"BLOCKER_REGISTER.json").exists() else None
if reg:
 ids=[x["id"] for x in reg["blockers"]]
 if len(ids)!=len(set(ids)): errs.append("dup blocker ids")
 for x in reg["blockers"]:
  for k in ["id","sev","status","criterion","measured","next"]:
   if k not in x: errs.append(f"{x.get('id')} missing {k}")
print("VALIDATE", "PASS" if not errs else errs)
sys.exit(1 if errs else 0)
