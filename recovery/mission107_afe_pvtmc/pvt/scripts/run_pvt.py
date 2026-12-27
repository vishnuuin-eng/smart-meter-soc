#!/usr/bin/env python3
"""Mission107 child A: AFE PVT transistor reruns (PGA 096 + LDO 098).
GF180 smart meter, schematic only, no push, production HOLD, <=105C.
ngspice-42. No candidate change, no spec relaxation: existing decks adapted
only in process lib / .options temp / Vdd (+ clock pulse amplitude, Ven).
PGA: mission096 chosen w1.25 iref15 Rf scale1.0 real ppolyf_u, dv -20/0/+20mV,
  gain nominal -8, gates |gain err|<=2%, asym<=0.5% (096 gate).
LDO: mission098 candidate (cmpb1 pullm32 Xpd W1/L5), iload 5mA (worst PSRR
  load in 098), ideal Vref 1.216V fixture retained, OP+PSRR AC per deck.
  Provisional vout gate +-1% of 2.493V (097); PSRR reported vs 098 measured
  >=30.7dB (a result, not a formal gate - flagged as regression if below).
Plan (60 decks): process tt/ss/ff x temp -40/27/105 @3.3V (9 cond) +
  supply 3.0/3.6V at tt27, ss105, ff-40 (6 cond) = 15 cond;
  PGA 15x3dv=45 tran, LDO 15 OP/AC. BG x4 NOT_RUN in this child
  (105/106 SNDR20 85.17-85.36dB stands; OP degeneracy at ff known).
Usage: run_pvt.py [anchor|all]  (anchor = subset, cached for all)
Labels: [M] measured.
"""
import subprocess, re, json, math, pathlib, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np

PVT = pathlib.Path(__file__).parent.parent
REC = PVT.parent.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
for d in ("decks", "logs", "raw"): (PVT / d).mkdir(exist_ok=True)

PROC = {"tt": "typical", "ss": "ss", "ff": "ff"}
CONDS = []  # (proc,temp,vdd)
for p in ("tt", "ss", "ff"):
    for t in (-40, 27, 105):
        CONDS.append((p, t, 3.3))
for p, t in (("tt", 27), ("ss", 105), ("ff", -40)):
    for v in (3.0, 3.6):
        CONDS.append((p, t, v))
def ctag(p, t, v):
    ts = f"m{-t}" if t < 0 else str(t)
    return f"{p}{ts}_v{str(v).replace('.', 'p')}"

# ---------- PGA deck adaptation ----------
pga_tmpl = (REC / "mission096_pga/decks/pga_nom_tt27_dc0.spice").read_text()
assert "iref=15.0u" in pga_tmpl and "r_length=182.286u" in pga_tmpl
assert "w=1.25u" in pga_tmpl

def pga_deck(name, proc, temp, vdd, dv):
    t = pga_tmpl
    lib = PROC[proc]
    t = t.replace("sm141064.ngspice typical\n", f"sm141064.ngspice {lib}\n")
    t = t.replace("sm141064.ngspice res_typical", f"sm141064.ngspice res_{lib}")
    t = t.replace(".options temp=27", f".options temp={temp}")
    t = t.replace("Vdd vdd 0 3.3", f"Vdd vdd 0 {vdd}")
    t = t.replace("Vm m 0 PULSE(3.3 0", f"Vm m 0 PULSE({vdd} 0")
    t = t.replace("Ven en 0 3.3", f"Ven en 0 {vdd}")
    t = t.replace("Vin vin 0 1.4500", f"Vin vin 0 {1.45 + dv/1000:.4f}")
    t = t.replace(t.splitlines()[0], name, 1)
    t = re.sub(r"write \S+raw.*",
               f"write {PVT}/raw/{name}.raw i(vdd) v(out) v(xpga.g1) v(xpga.g2) "
               f"v(xbuf.g1) v(xbuf.g2) v(chn) v(chn_b) v(chp) v(chp_b) v(vdd)", t)
    assert f"temp={temp}" in t and f"Vdd vdd 0 {vdd}" in t and "Vchop" not in t
    return t

# ---------- LDO deck adaptation ----------
ldo_tmpl = (REC / "mission098_ldo/decks/fin_ac_tt27_il5m_psrr.spice").read_text()
assert "cmpb=1" in ldo_tmpl and "pullm=32" in ldo_tmpl and "Iload out 0 5m" in ldo_tmpl

def ldo_deck(name, proc, temp, vdd):
    t = ldo_tmpl
    lib = PROC[proc]
    t = t.replace("sm141064.ngspice typical\n", f"sm141064.ngspice {lib}\n")
    t = t.replace("sm141064.ngspice res_typical", f"sm141064.ngspice res_{lib}")
    t = t.replace(".options temp=27", f".options temp={temp}")
    t = t.replace("Vdd vdd 0 DC 3.3 AC 1", f"Vdd vdd 0 DC {vdd} AC 1")
    t = t.replace(t.splitlines()[0], name, 1)
    # richer OP print (same OP), wrdata to local raw
    t = t.replace("print v(out) i(vdd) v(vpre) v(gpre)",
                  "print v(out) i(vdd) v(vpre) v(vsw) v(gpre) v(xldo.cout2)")
    t = re.sub(r"wrdata \S+ vm\(out\)", f"wrdata {PVT}/raw/{name}_psrr.csv vm(out)", t)
    assert f"temp={temp}" in t and f"DC {vdd} AC 1" in t
    return t

# ---------- run ----------
def run_one(job):
    name, deck = job
    (PVT / f"decks/{name}.spice").write_text(deck)
    raw_ok = (PVT / f"raw/{name}.raw").exists() or (PVT / f"raw/{name}_psrr.csv").exists()
    if (PVT / f"logs/{name}.log").exists() and raw_ok:
        return name, 0, "cached"
    t0 = time.time()
    try:
        r = subprocess.run([NG, "-b", str(PVT / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=180)
        out, rc = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired:
        out, rc = "TIMEOUT 180s\n", -1
    (PVT / f"logs/{name}.log").write_text(out)
    return name, rc, f"{time.time()-t0:.1f}s"

def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")

ANCHOR_CONDS = [("tt", 27, 3.3), ("ss", 105, 3.0), ("ff", -40, 3.6)]
mode = sys.argv[1] if len(sys.argv) > 1 else "all"
conds = ANCHOR_CONDS if mode == "anchor" else CONDS
jobs = []
for p, t, v in conds:
    for dv in (-20, 0, 20):
        n = f"pga_{ctag(p,t,v)}_{dvtag(dv)}"
        jobs.append((n, pga_deck(n, p, t, v, dv)))
    n = f"ldo_{ctag(p,t,v)}_il5m"
    jobs.append((n, ldo_deck(n, p, t, v)))
print(f"{mode}: {len(jobs)} decks", flush=True)
with ThreadPoolExecutor(max_workers=3) as ex:
    for name, rc, dt in ex.map(run_one, jobs):
        print(name, rc, dt, flush=True)

# ---------- analysis ----------
def parse_raw(path):
    txt = path.read_text(errors="ignore")
    head, _, body = txt.partition("Values:")
    vars_ = [ln.split()[1] for ln in head.splitlines()
             if len(ln.split()) >= 3 and ln.split()[0].isdigit()]
    a = np.fromstring(body, sep=" ").reshape(-1, len(vars_) + 1)[:, 1:]
    return {v: a[:, j] for j, v in enumerate(vars_)}

def pga_stats(name):
    dd = parse_raw(PVT / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    P = 2.44140625e-6; m = t >= t.max() - 2 * P
    clocks = np.vstack([dd[k] for k in ("v(chn)", "v(chn_b)", "v(chp)", "v(chp_b)")])
    terms = np.vstack([dd[k] for k in ("v(xpga.g1)", "v(xpga.g2)", "v(xbuf.g1)", "v(xbuf.g2)")])
    oxide = float(max(np.max(clocks[:, m].max(axis=0) - terms[:, m].min(axis=0)),
                      np.max(terms[:, m].max(axis=0) - clocks[:, m].min(axis=0))))
    return dict(mean=float(np.mean(vv[m])), ripple_mV=float((vv[m].max()-vv[m].min())*1e3),
                idd_mA=float(-np.mean(dd["i(vdd)"][m])*1e3), oxide_V=round(oxide, 3))

def log_bad(name):
    txt = (PVT / f"logs/{name}.log").read_text(errors="ignore") if (PVT / f"logs/{name}.log").exists() else ""
    return [w for w in ("TIMEOUT", "error", "abort", "timestep too small", "singular")
            if w.lower() in txt.lower()]

res = {"meta": dict(mission="107 child A AFE PVT", mode=mode, ngspice="42",
                    candidates="PGA096 w1.25 iref15 Rf1.0; LDO098 cmpb1/pull32/Xpd; BG NOT_RUN",
                    gates=dict(pga_gain_err_pct_abs_max=2.0, pga_asym_pct_max=0.5,
                               ldo_vout_V_provisional=[2.468, 2.518],
                               ldo_psrr_ref_dB_098_measured_min=30.7),
                    note="schematic only, production HOLD, no push, <=105C, ideal LDO Vref fixture"),
       "pga": [], "ldo": []}
for p, t, v in conds:
    st, bad = {}, []
    for dv in (-20, 0, 20):
        n = f"pga_{ctag(p,t,v)}_{dvtag(dv)}"; bad += log_bad(n)
        st[dv] = pga_stats(n) if (PVT / f"raw/{n}.raw").exists() else None
    if all(st.values()):
        gp = (st[20]["mean"]-st[0]["mean"])/.02; gm = (st[-20]["mean"]-st[0]["mean"])/-.02
        rec = dict(cond=ctag(p,t,v), proc=p, temp_C=t, vdd_V=v,
                   gain_err_pct=round(((gp+gm)/2/-8-1)*100, 3),
                   asym_pct=round(abs(gp-gm)/8*100, 3),
                   offset_inref_uV=round((st[0]["mean"]-1.45)*1e6/8, 1),
                   ripple_pp_mV=round(st[20]["ripple_mV"], 2),
                   idd_mA=round(st[0]["idd_mA"], 4),
                   oxide_bound_V=max(st[d]["oxide_V"] for d in st),
                   log_flags=sorted(set(bad)))
        rec["pass"] = bool(abs(rec["gain_err_pct"]) <= 2.0 and rec["asym_pct"] <= 0.5 and not bad)
    else:
        rec = dict(cond=ctag(p,t,v), proc=p, temp_C=t, vdd_V=v,
                   log_flags=sorted(set(bad)), error="missing raw"); rec["pass"]=False
    res["pga"].append(rec); print("PGA", rec, flush=True)

for p, t, v in conds:
    n = f"ldo_{ctag(p,t,v)}_il5m"; bad = log_bad(n)
    txt = (PVT / f"logs/{n}.log").read_text(errors="ignore")
    pp = {m.group(1): float(m.group(2)) for m in
          re.finditer(r"^([vi]\([a-z0-9_.]+\))\s*=\s*([-.\deE+]+)", txt, re.M)}
    rows = []
    fcsv = PVT / f"raw/{n}_psrr.csv"
    if fcsv.exists():
        for ln in fcsv.read_text().splitlines():
            q = ln.split()
            if len(q) >= 2:
                try: rows.append((float(q[0]), float(q[1])))
                except ValueError: pass
    pts = [(f, -20*math.log10(max(mag, 1e-12))) for f, mag in rows if f > 0]
    rec = dict(cond=ctag(p,t,v), proc=p, temp_C=t, vdd_V=v, iload_mA=5,
               vout_V=pp.get("v(out)"),
               idd_mA=round(-pp["i(vdd)"]*1e3, 4) if "i(vdd)" in pp else None,
               iq_uA=round((-pp["i(vdd)"]-5e-3-pp.get("v(out)",0)/24930)*1e6, 1) if "i(vdd)" in pp else None,
               vpre_V=pp.get("v(vpre)"), vgpre_V=pp.get("v(gpre)"),
               cout2_V=pp.get("v(xldo.cout2)"), log_flags=sorted(set(bad)))
    if pts:
        band = [q for q in pts if 100 <= q[0] <= 1e7]; mn = min(band, key=lambda x: x[1])
        def at(f): return round(min(pts, key=lambda x: abs(math.log10(x[0]/f)))[1], 2)
        rec.update(psrr_min_dB=round(mn[1], 2), f_min_Hz=round(mn[0]),
                   psrr_1k_dB=at(1e3), psrr_100k_dB=at(1e5), psrr_819k_dB=at(819200))
    rec["vout_pass_prov"] = bool(rec["vout_V"] and 2.468 <= rec["vout_V"] <= 2.518)
    rec["psrr_vs_098"] = ("ge_30.7" if rec.get("psrr_min_dB", 0) >= 30.66 else "BELOW_098_MIN")
    rec["latch"] = bool(rec["vout_V"] is not None and rec["vout_V"] < 1.0)
    res["ldo"].append(rec); print("LDO", rec, flush=True)

if mode == "all":
    pg, ld = res["pga"], res["ldo"]
    res["summary"] = dict(
        n_decks=len(jobs),
        pga_gain_err_range_pct=[min(r["gain_err_pct"] for r in pg), max(r["gain_err_pct"] for r in pg)],
        pga_asym_max_pct=max(r["asym_pct"] for r in pg),
        pga_asym_worst=max(pg, key=lambda r: r["asym_pct"])["cond"],
        pga_ripple_max_mVpp=max(r["ripple_pp_mV"] for r in pg),
        pga_offset_range_uV=[min(r["offset_inref_uV"] for r in pg), max(r["offset_inref_uV"] for r in pg)],
        pga_idd_range_mA=[min(r["idd_mA"] for r in pg), max(r["idd_mA"] for r in pg)],
        pga_oxide_max_V=max(r["oxide_bound_V"] for r in pg),
        pga_fails=[r["cond"] for r in pg if not r["pass"]],
        ldo_vout_range_V=[min(r["vout_V"] for r in ld), max(r["vout_V"] for r in ld)],
        ldo_psrr_min_dB=min(r["psrr_min_dB"] for r in ld),
        ldo_psrr_worst=max(ld, key=lambda r: -r["psrr_min_dB"])["cond"],
        ldo_iq_range_uA=[min(r["iq_uA"] for r in ld), max(r["iq_uA"] for r in ld)],
        ldo_vout_fails_prov=[r["cond"] for r in ld if not r["vout_pass_prov"]],
        ldo_psrr_below_098=[r["cond"] for r in ld if r["psrr_vs_098"] != "ge_30.7"],
        ldo_latch=[r["cond"] for r in ld if r["latch"]])
    print(json.dumps(res["summary"], indent=1))
json.dump(res, open(PVT / f"results_{mode}.json", "w"), indent=1)
print("WROTE", PVT / f"results_{mode}.json")
