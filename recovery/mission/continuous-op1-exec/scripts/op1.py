"""OP-1 cap1 owner-approved 2026-12-22: OP extraction tt/27C/3.3V, 19 devices.
Foundry send NOT authorized. Every invocation counts incl failure."""
import subprocess,json,hashlib,os,time
NG=os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
deck="decks/op1_tt_t27_v33.spice"; log="logs/op1_tt_t27_v33.log"
led={"cap":1,"count":0,"entries":[],"approval":"owner OP-1 cap1 only; send separate not authorized; Phase B147 HOLD"}
if os.path.exists("ledger.json"): raise SystemExit("ledger exists - cap already spent?")
led["count"]+=1
led["entries"].append({"deck":deck,"sha256":hashlib.sha256(open(deck,'rb').read()).hexdigest(),"t":time.time()})
json.dump(led,open("ledger.json","w"),indent=1)
r=subprocess.run([NG,"-b",deck],capture_output=True,text=True,timeout=300)
open(log,"w").write(r.stdout+"\nSTDERR\n"+r.stderr)
led["entries"][0]["rc"]=r.returncode
json.dump(led,open("ledger.json","w"),indent=1)
print("rc",r.returncode,"log bytes",len(r.stdout))
