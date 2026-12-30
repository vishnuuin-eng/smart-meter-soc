import json,os,sys
H=os.path.dirname(os.path.abspath(__file__))
ok=True
for f in ["REPORT.md","digital/REPORT.md","digital/drt_analysis.md","analog/REPORT.md","analog/analog143_routed.gds","analog/analog143_routed_nofill.png","interface/REPORT.md","interface/pin_map.csv","interface/interface_nets.csv","interface/escape_routes.csv"]:
    e=os.path.exists(os.path.join(H,f)); print(f,"OK" if e else "MISSING"); ok&=e
d=json.load(open(os.path.join(H,"analog/route143.json")))
print("analog nets",len(d),"clean",sum(1 for v in d.values() if not v["fails"]))
s=json.load(open(os.path.join(H,"analog/short_pairs.json")))
print("analog short pairs (retained FAIL)",len(s))
print("PROBE143 PASS" if ok else "PROBE143 FAIL"); sys.exit(0 if ok else 1)
