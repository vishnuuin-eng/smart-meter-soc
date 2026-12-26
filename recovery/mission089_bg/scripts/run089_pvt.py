#!/usr/bin/env python3
"""Mission089-B: measured PVT extension of mission068 BG trim decks.
1) Vdd sweep nominal: tt/ss/ff x -40/27/105C x Vdd 3.0/3.3/3.6, code128
   (+code0/255 at 27C for LSB vs Vdd). DAC digital pins scale with Vdd.
2) ff no-OP retry: const seeds114-116, twopoint seeds117-120 (codes/k
   from results068.json), original options vs itl1=2000/gmin=1e-10.
Deck generator imported from mission068 run068.py (exec up to phase code).
"""
import subprocess, re, json, pathlib, concurrent.futures
REC = pathlib.Path(__file__).resolve().parents[2]
M = pathlib.Path(__file__).resolve().parent.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
src = (REC / "mission068_bg/scripts/run068.py").read_text()
ns = {"__file__": str(REC / "mission068_bg/scripts/run068.py")}
exec(src.split("res = {")[0], ns)
deck_op = ns["deck_op"]
r068 = json.load(open(REC / "mission068_bg/results/results068.json"))
dV_dalpha = r068["nominal_dac"]["dV_dalpha_V_tt27"]; T0 = 300.15

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                       capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    (M / f"logs/{name}.log").write_text(out)
    d = {}
    for k in ("v(vref)", "i(vdd)", "i(vsibp)"):
        mm = re.search(re.escape(k) + r'\s*=\s*([-+.0-9eE]+)', out)
        d[k] = float(mm.group(1)) if mm else None
    d["converged"] = d["v(vref)"] is not None and "singular" not in out.lower()
    return name, d

jobs = []
for c in ("tt", "ss", "ff"):
    for t in (-40, 27, 105):
        for vdd in (3.0, 3.3, 3.6):
            deck = deck_op(c, t, code=128).replace("Vdd vdd 0 3.3", f"Vdd vdd 0 {vdd}")
            deck = re.sub(r"(Vs\w+ s\w+ 0 )3\.3", rf"\g<1>{vdd}", deck)
            deck = re.sub(r"(Vsb\w+ sb\w+ 0 )3\.3", rf"\g<1>{vdd}", deck)
            jobs.append((f"pvt_{c}_{t}_v{vdd}", deck))
    for code in (0, 255):
        for vdd in (3.0, 3.6):
            deck = deck_op(c, 27, code=code).replace("Vdd vdd 0 3.3", f"Vdd vdd 0 {vdd}")
            deck = re.sub(r"(Vs\w+ s\w+ 0 )3\.3", rf"\g<1>{vdd}", deck)
            deck = re.sub(r"(Vsb\w+ sb\w+ 0 )3\.3", rf"\g<1>{vdd}", deck)
            jobs.append((f"pvt_{c}_27_code{code}_v{vdd}", deck))

# ff no-OP retry
retry = []
for s in (114, 115, 116):
    code = r068["mc"]["const_ff"]["codes"][str(s)]
    for t in (-40, 27, 85, 105):
        retry.append((f"retry_const_ff_s{s}_{t}", deck_op("ff", t, code=code, mismatch=1, seed=s)))
for s in (117, 118, 119, 120):
    code = r068["mc"]["twopoint_ff"]["codes"][str(s)]
    k = r068["mc"]["twopoint_ff"]["k_uV_K"][str(s)] * 1e-6
    alpha = k * T0 / dV_dalpha
    for t in (-40, 27, 85, 105):
        retry.append((f"retry_twop_ff_s{s}_{t}",
                      deck_op("ff", t, code=code, mismatch=1, seed=s, alpha_ptat=alpha)))
jobs += retry
jobs += [(n + "_relax", d.replace("itl1=500", "itl1=2000").replace("gmin=1e-12", "gmin=1e-10"))
         for n, d in retry]

with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    res = dict(ex.map(run_one, jobs))
json.dump(res, open(M / "results/pvt089.json", "w"), indent=1)
for n in sorted(res):
    d = res[n]
    print(n, "vref=", d["v(vref)"], "idd_uA=", None if d["i(vdd)"] is None else round(-d["i(vdd)"]*1e6, 1))
print("RUN089_PVT_DONE", len(res))
