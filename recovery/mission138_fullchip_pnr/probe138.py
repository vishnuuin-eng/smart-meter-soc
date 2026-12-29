import json,os
H=os.path.dirname(os.path.abspath(__file__))
m=json.load(open(os.path.join(H,"metrics.json")))
assert abs(m["global_route__wirelength"]-4500552)<1
assert m["timing__setup__wns"]==0
cfg=open(os.path.join(H,"trial/pnr/config138.yaml")).read()
assert cfg.count("location:")==12 and "2726.1" in cfg
print("probe138 PASS wirelength",m["global_route__wirelength"])
