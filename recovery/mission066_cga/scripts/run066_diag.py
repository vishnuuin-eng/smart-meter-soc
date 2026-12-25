#!/usr/bin/env python3
"""Mission066 diagnostics: ota_I follower offset + open-loop Aol/UGB (Cload 5p)."""
import subprocess, json, os, math
BASE = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission066_cga")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
BLOCKS = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission060_pga_vcm/blocks060.spice")

def head(corner, temp):
    c = {"tt": "typical"}.get(corner, corner)
    return f""".include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {c}
.lib {PDK}/sm141064.ngspice bjt_{c}
.lib {PDK}/sm141064.ngspice res_{c}
.lib {PDK}/sm141064.ngspice mimcap_{c}
.options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
.include {BLOCKS}
Vdd vdd 0 3.3
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
"""

def run(name, deck):
    p = f"{BASE}/decks/{name}.spice"; open(p, "w").write(deck)
    r = subprocess.run(["ngspice", "-b", p], capture_output=True, text=True, timeout=300)
    open(f"{BASE}/results/{name}.log", "w").write(r.stdout + r.stderr)
    return r.stdout + r.stderr

results = {}
for corner, temp in [("tt", 27), ("ss", 105), ("ff", -40)]:
    name = f"ota_follower_{corner}{temp}"
    log = run(name, f"""m066 ota_I follower {corner}{temp}
{head(corner, temp)}Vin inp 0 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cl out 0 5p
.dc Vin 1.2 2.0 0.1
.control
set width=1000
run
print v(inp) v(out) i(Vdd) v(pb_tail) v(pb_fold) v(nb_cascn)
.endc
.end
""")
    rows = []
    for line in log.splitlines():
        f = line.split()
        if len(f) >= 8:
            try:
                v = [float(x) for x in f[2:8]]
                if 1.1 < v[0] < 2.1:
                    rows.append(dict(vin=v[0], vout=v[1], offset_uV=(v[1] - v[0]) * 1e6,
                                     idd_uA=-v[2] * 1e6, pb_tail=v[3], pb_fold=v[4], nb_cascn=v[5]))
            except Exception: pass
    name2 = f"ota_ac_{corner}{temp}"
    run(name2, f"""m066 ota_I ac {corner}{temp} inn=inp=1.65 Cload5p
{head(corner, temp)}Vin inp 0 1.65 AC 1
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_I
Vfb inn 0 1.65
Cl out 0 5p
.ac dec 20 10 100Meg
.control
run
wrdata {BASE}/results/{name2}.txt vm(out) vp(out)
.endc
.end
""")
    pts = []
    for line in open(f"{BASE}/results/{name2}.txt"):
        f = [float(x) for x in line.split()]; pts.append((f[0], f[1]))
    ugb = next((f for f, g in pts if g < 1), None)
    results[corner] = dict(temp=temp, follower=rows,
                           Aol_dB=20 * math.log10(pts[0][1]), UGB_Hz=ugb,
                           gain_1MHz_dB=20 * math.log10(min(pts, key=lambda p: abs(p[0] - 1e6))[1]))
    print(corner, "follower_off_uV@1.6/1.7=",
          [round(r["offset_uV"], 1) for r in rows if abs(r["vin"] - 1.6) < 0.01 or abs(r["vin"] - 1.7) < 0.01],
          f"Aol={results[corner]['Aol_dB']:.1f}dB UGB={ugb/1e6:.2f}MHz idd={rows[0]['idd_uA']:.0f}uA")
json.dump(results, open(f"{BASE}/results/ota_diag066.json", "w"), indent=1)
print("done diag")
