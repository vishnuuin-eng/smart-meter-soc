import json,hashlib
r=json.load(open("results.json"))["op1"]
assert len(r["devices"])==19 and r["spent"]==1
assert hashlib.sha256(open(r["deck"],"rb").read()).hexdigest()==r["deck_sha256"]
assert all(d["sat_margin_V"]>0 for d in r["devices"])
led=json.load(open("ledger.json")); assert led["count"]==1 and led["entries"][0]["rc"]==0
print("verify PASS 19/19")
