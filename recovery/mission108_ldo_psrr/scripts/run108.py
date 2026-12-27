#!/usr/bin/env python3
"""Mission108 LDO PSRR>=30dB cold/low-V compensation screen + final PVT.
Base = Mission098 candidate. Schematic only, no push, production HOLD.
Usage: run108.py screen|final|probe
Decks generated under ../decks, raw csv ../raw, results ../results/*.json
"""
import json, math, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent.parent
REC = HERE.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
BASE = dict(cc=3e-12, rz=150e3, cff=10e-12, cfb=6e-12, cfo=0.01e-12,
            rg=1e3, ibuf=200e-6, bufm=32, passm=200)
CONDS = {  # name: (lib, temp, vdd)
 "ssm40_v3p3": ("ss", -40, 3.3), "ffm40_v3p0": ("ff", -40, 3.0),
 "ttm40_v3p3": ("tt", -40, 3.3), "tt27_v3p0": ("tt", 27, 3.0),
 "ss27_v3p3": ("ss", 27, 3.3), "tt27_v3p3": ("tt", 27, 3.3),
 "ss105_v3p0": ("ss", 105, 3.0), "ss105_v3p3": ("ss", 105, 3.3),
 "ffm40_v3p3": ("ff", -40, 3.3), "tt105_v3p3": ("tt", 105, 3.3),
 "ff105_v3p3": ("ff", 105, 3.3), "tt27_v3p6": ("tt", 27, 3.6),
 "ssm40_v3p0": ("ss", -40, 3.0), "ttm40_v3p0": ("tt", -40, 3.0),
}
ANCHOR107 = {"ssm40_v3p3": 28.38, "ffm40_v3p0": 28.29, "ttm40_v3p3": 29.56,
             "tt27_v3p0": 29.14, "ss27_v3p3": 29.78, "tt27_v3p3": 32.27,
             "ss105_v3p0": 30.67}

def deck(name, cond, par, iload=5e-3, kind="psrr"):
    lib, temp, vdd = CONDS[cond]
    lib = "typical" if lib=="tt" else lib
    p = dict(BASE); p.update(par)
    ps = " ".join(f"{k}={v:g}" for k, v in p.items())
    ac_vdd = 1 if kind == "psrr" else 0
    ac_ref = 1 if kind == "peak" else 0
    inj = "Vinj fb fbx DC 0 AC 1\n" if kind == "loop" else "Rfb fb fbx 0.01\n"
    wr = {"psrr": "vm(out)", "peak": "vm(out)",
          "loop": "vr(fbx) vi(fbx) vr(fb) vi(fb)"}[kind]
    return f"""{name}
.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice
.param fnoicor=0
.param sw_stat_mismatch=0
.param sw_stat_global=0
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {lib}
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_{lib}
.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6
.include {HERE}/deps/blocks049.spice
.include {HERE}/deps/blocks051.spice
.include {HERE}/deps/blocks054.spice
.include {HERE}/src/ldo108.spice
Vdd vdd 0 DC {vdd} AC {ac_vdd}
Rpre vdd vsw 5
Cpre vpre 0 1e-07
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=2
Vref vref 0 DC 1.216 AC {ac_ref}
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn vdd vsw vpre fb fbx ns gc gpre ldo108 {ps} prem=100 cgpre=5e-12 rgpd=3.3e+06 revm=8 revl=5e-07 cmpa=1 cmpb=1 pullm=32 divl=0.000135229 tailm=2 cmpw=2e-06 cmpl=2e-06 loadm=1 invpm=1 invpl=2e-06 invnm=1 invnl=2e-06 pdm=1 pdw=1e-06 pdl=5e-06 pdnbm=0.0001 pdbm=0.0001 pddm=0.0001 pdgrm=0.0001 pdgcm=0.0001 hysm=0.0001 alnm=0.0001
{inj}Iload out 0 {iload:g}
Cout oc 0 1.5e-07
Resr out oc 0.05
Rbleed out 0 24930
Dclamp 0 out dmod
.model dmod d(is=1e-14)
.nodeset v(out)=2.493 v(vpre)={vdd} v(vsw)={vdd} v(gpre)=0 v(fb)=1.216 v(fbx)=1.216
.control
op
print v(out) i(vdd) v(vpre) v(gpre)
ac dec 20 10 100meg
set filetype=ascii
wrdata {HERE}/raw/{name}.csv {wr}
.endc
.end
"""

def run_one(job):
    name, cond, par, iload, kind = job
    dp = HERE / f"decks/{name}.spice"
    dp.write_text(deck(name, cond, par, iload, kind))
    r = subprocess.run([NG, "-b", str(dp)], capture_output=True, text=True, timeout=300)
    (HERE / f"logs/{name}.log").write_text(r.stdout + r.stderr)
    rec = dict(name=name, cond=cond, par=par, iload_mA=iload*1e3, kind=kind, rc=r.returncode)
    m = re.search(r"v\(out\)\s*=\s*([-\d.]+(?:[eE][+-]?\d+)?)", r.stdout)
    rec["vout_V"] = float(m.group(1)) if m else None
    m = re.search(r"i\(vdd\)\s*=\s*([-\d.]+(?:[eE][+-]?\d+)?)", r.stdout)
    if m and rec["vout_V"]:
        rec["iq_uA"] = round((-float(m.group(1)) - iload - rec["vout_V"]/24930)*1e6, 1)
    rows = []
    csv = HERE / f"raw/{name}.csv"
    if csv.exists():
        for ln in csv.read_text().splitlines():
            q = ln.split()
            try: rows.append([float(x) for x in q])
            except ValueError: pass
    if kind == "psrr" and rows:
        pts = [(f, -20*math.log10(max(mag, 1e-12))) for f, mag in
               ((r[0], r[1]) for r in rows if len(r) >= 2) if f > 0]
        band = [q for q in pts if 100 <= q[0] <= 1e7]
        mn = min(band, key=lambda x: x[1])
        at = lambda f: round(min(pts, key=lambda x: abs(math.log10(x[0]/f)))[1], 2)
        rec.update(psrr_min_dB=round(mn[1], 2), f_min_Hz=round(mn[0]),
                   psrr_819k_dB=at(819200), psrr_100k_dB=at(1e5))
    if kind == "peak" and rows:
        pts = [(r[0], 20*math.log10(max(r[1], 1e-12))) for r in rows if len(r) >= 2 and r[0] > 0]
        dc = pts[0][1]
        rec.update(peak_dB=round(max(v for f, v in pts if f <= 1e7) - dc, 3),
                   dc_gain_dB=round(dc, 2))
    if kind == "loop" and rows:
        # loop gain T = -Vfb/Vfbx approx (injection in series fb-fbx)
        pts = []
        for r in rows:
            if len(r) >= 5 and r[0] > 0:
                den = complex(r[1], r[2]); num = complex(r[3], r[4])
                if abs(den) > 0: pts.append((r[0], -num/den))
        rec["loop_pts"] = len(pts)
        # unity crossing + PM
        for (f1, t1), (f2, t2) in zip(pts, pts[1:]):
            if abs(t1) >= 1 >= abs(t2):
                ph = math.degrees(math.atan2(t2.imag, t2.real))
                rec.update(ugb_Hz=round(f2), pm_deg=round(180+ph, 1)); break
    print(rec, flush=True)
    return rec

def run_jobs(jobs, out):
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(run_one, jobs))
    (HERE / f"results/{out}").write_text(json.dumps(res, indent=1))
    return res

VARIANTS = {
 "base": {}, "cff5": {"cff": 5e-12}, "cff20": {"cff": 20e-12},
 "cff30": {"cff": 30e-12}, "cc1p5": {"cc": 1.5e-12}, "cc6": {"cc": 6e-12},
 "rz75k": {"rz": 75e3}, "rz300k": {"rz": 300e3}, "cfb3": {"cfb": 3e-12},
 "cfb12": {"cfb": 12e-12}, "rg500": {"rg": 500}, "rg2k": {"rg": 2e3},
 "ibuf300": {"ibuf": 300e-6}, "bufm64": {"bufm": 64},
 "cfo0p1": {"cfo": 0.1e-12}, "cfo1": {"cfo": 1e-12},
 "passm300": {"passm": 300},
}

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "screen"
    if mode == "screen":
        jobs = [(f"scr_{v}_{c}", c, par, 5e-3, "psrr")
                for v, par in VARIANTS.items()
                for c in ("ssm40_v3p3", "ffm40_v3p0")]
        res = run_jobs(jobs, "screen.json")
        for v in VARIANTS:
            rr = [r for r in res if r["name"].startswith(f"scr_{v}_")]
            print(v, [(r["cond"], r.get("psrr_min_dB"), r.get("vout_V")) for r in rr])
    elif mode == "probe":
        res = run_jobs([("probe_base_ssm40", "ssm40_v3p3", {}, 5e-3, "psrr")],
                       "probe.json")
        print("anchor107 ssm40 psrr 28.38, got", res[0].get("psrr_min_dB"))
