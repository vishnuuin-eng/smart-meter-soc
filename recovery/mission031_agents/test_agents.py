import json,sys
sys.path.insert(0,'.')
from agents import run_all, MatchingAgent, RoutingAgent, AuditAgent
sizing=json.load(open('../mission029_unitfinger/sizing029.json'))
devices=[{"name":r["name"],"W":r["clean_W"],"L":r["clean_L"],"clean_W":r["clean_W"],"clean_L":r["clean_L"],"clean_fingers":r["clean_fingers"],"count":r["count"]} for r in sizing["rows"]]
ctx={"devices":devices,"fingers_each":14,"lines":93,"channel_um":11,"claims":[{"evidence":"[E]"}]}
res=run_all(ctx)
assert len(res)==15, len(res)
for r in res: print(r["agent"],r["choice"])
m=MatchingAgent().decide(ctx); assert abs(m["options"]["centroid_A"]-m["options"]["centroid_B"])<0.5
assert RoutingAgent().decide({"lines":93,"channel_um":2})["options"]["layers_needed"]>=19
assert AuditAgent().decide({"claims":[{"evidence":"[M]"}]})["choice"]=="REJECT"
json.dump(res,open("agents_output.json","w"),indent=1)
print("ALL PASS 15/15 agents")
