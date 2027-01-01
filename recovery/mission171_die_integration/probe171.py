#!/usr/bin/env python3
"""Mission171 probe: verify audit artefacts + headline numbers (no GDS needed)."""
import json, os, sys
d = os.path.dirname(os.path.abspath(__file__))
ok = True
def chk(name, cond):
    global ok
    print(("PASS" if cond else "FAIL"), name); ok = ok and cond
for f in ["REPORT.md","digital_audit.md","analog_interface.md","fullchip171.png",
          "merge171.py","render171.py","audit171.py","merge171.json","audit171.json"]:
    chk(f"exists {f}", os.path.exists(os.path.join(d,f)) and os.path.getsize(os.path.join(d,f))>0)
m = json.load(open(os.path.join(d,"merge171.json")))
chk("comps 61392", m["comps"]==61392)
chk("no missing cells/vias", m["missing"]=={} and m["via_missing"]=={})
chk("bbox die", m["bbox_um"]==[26.0,26.0,3274.02,3274.02])
a = json.load(open(os.path.join(d,"audit171.json")))
chk("density M2 25.53", a["density_die_pct"]["M2"]==25.53)
chk("density COMP 29.44", a["density_die_pct"]["COMP"]==29.44)
print("PROBE171", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
