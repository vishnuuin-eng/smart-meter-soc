#!/usr/bin/env python3
"""MISSION014 chopper cold swing sweep: C13 branch swing {1.9,2.2} x NMOS w{1.5,3} at ss-40, best at ff-40, then tt/ff125/ss125 reverify + re-balance. Hard cap 18 decks, all counted. Adapted from mission013 run013.py (same base/D extraction, +fold plateau). No push."""
import json, math, re, subprocess, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
M011 = HERE.parents[1]/"smrecovery011/analog"
CAP = 18
LEDGER = HERE/"ledger.json"
BASE = (M011/"decks/chop_tt27_inI2dnb21k.spice").read_text()
CORNERS = {"tt27":("typical",27,3.3), "ff125":("ff",125,3.6), "ss125":("ss",125,3.0),
           "ffm40":("ff",-40,3.6), "ssm40":("ss",-40,3.0)}
H_NS = 1220.7031            # SC period = chop half-period
CTR_NS = H_NS - 27.0        # chop transition centre (012: fall 1182.7 rise-end 1204.7)

def ledger_load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else []

def run_ngspice(name, deck_text, kind):
    assert len(ledger_load()) < CAP, f"CAP {CAP} reached, refusing {name}"
    (HERE/"decks"/f"{name}.spice").write_text(deck_text)
    t0 = time.time()
    try:
        r = subprocess.run(["/home/hatch/workspace/tools/ngspice/bin/ngspice","-b",
                            str(HERE/"decks"/f"{name}.spice")],
                           capture_output=True, text=True, timeout=900)
        rc, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = -99, (e.stdout or b"").decode(errors="ignore") + "\nTIMEOUT"
    wall = time.time()-t0
    led = ledger_load(); led.append(dict(n=len(led)+1, name=name, kind=kind, rc=rc,
                                         wall_s=round(wall,1)))
    LEDGER.write_text(json.dumps(led, indent=1))
    (HERE/"logs"/f"{name}.log").write_text(out[-8000:])
    print(f"[{len(led)}/{CAP}] {name} rc={rc} {wall:.1f}s", flush=True)
    return rc, out

def parse_raw(path):
    txt = Path(path).read_text(); head, vals = txt.split("Values:",1)
    nv = int([l for l in head.splitlines() if l.startswith("No. Variables")][0].split(":")[1])
    names, inv = [], False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv = True; continue
        if inv:
            p = l.split()
            if len(p) >= 2 and p[0].isdigit(): names.append(p[1])
    data = np.fromstring(vals.replace(",", " "), sep=" ")
    return names, data.reshape(-1, nv+1)[:,1:]

def chop_extract(raw):
    names, arr = parse_raw(raw); idx = {n:i for i,n in enumerate(names)}; t = arr[:,0]
    at = lambda node,ts: float(np.interp(ts,t,arr[:,idx[node]]))
    T = H_NS*1e-9
    vs = [at("v(out)", n*T+1140e-9) for n in range(12)]
    dx = [(x-0.2*math.copysign(1,x))*1e6 for x in np.diff(vs)[3:]]
    pair = [(dx[i]+dx[i+1])/2 for i in range(0,8,2)]
    asym = [(at("v(xota.nd1c)",(H_NS-38+k*H_NS)*1e-9-5e-9)
             -at("v(xota.nd2c)",(H_NS-38+k*H_NS)*1e-9-5e-9))*1e3 for k in range(2,6)]
    m = (t>4*T)&(t<11*T); nb = arr[m,idx["v(nb_cascn)"]]
    res = dict(pair_avg_uv=[round(x,2) for x in pair],
        D_pair_mean_uv=round(sum(pair)/len(pair),2),
        gate500_pass=bool(abs(sum(pair)/len(pair))<=500),
        ripple_pk_mv=round(max(abs(dx[i]-pair[i//2]) for i in range(8))/1000.0,4),
        asym_mean_mV=round(sum(asym)/len(asym),4),
        nb_mean_V=round(float(nb.mean()),4),
        nb_pkpk_mV=round(float((nb.max()-nb.min())*1000),1))
    # diagnostics: cascode-source node excursion in settled cycles
    for nd in ("nd1c","nd2c","nd1a","nd2a","nd1b","g1"):
        v = arr[m,idx[f"v(xota.{nd})"]]
        res[f"{nd}_minmax_V"] = [round(float(v.min()),3), round(float(v.max()),3)]
    # settled fold plateau: mid-phase samples (transitions at CTR+k*H)
    plat=[]
    for k in range(5,11):
        ts=(CTR_NS-610.35+k*H_NS)*1e-9
        plat.append(at("v(xota.nd1a)",ts)); plat.append(at("v(xota.nd2a)",ts))
    res["fold_plateau_V"]=[round(min(plat),4),round(sum(plat)/len(plat),4),round(max(plat),4)]
    platc=[]
    for k in range(5,11):
        ts=(CTR_NS-610.35+k*H_NS)*1e-9
        platc.append(at("v(xota.nd1c)",ts)); platc.append(at("v(xota.nd2c)",ts))
    res["casc_plateau_V"]=[round(min(platc),4),round(sum(platc)/len(platc),4),round(max(platc),4)]
    if "i(vdd)" in idx:
        res["idd_tran_mean_uA"] = round(float(-arr[m,idx["i(vdd)"]].mean()*1e6),2)
    return res

# ---- switch network generation ----
# connections: (name, a, b, phase) phase 0=chop(on in phase0), 1=chop_b
IN_SW = [("swi1","inp","g1",0),("swi2","inn","g1",1),("swi3","inn","g2",0),("swi4","inp","g2",1)]
A_SW  = [("swa1","nd1a","nd1c",0),("swa2","nd1a","nd2c",1),("swa3","nd2a","nd2c",0),("swa4","nd2a","nd1c",1)]
B_SW  = [("swb1","nd1b","nd1c",0),("swb2","nd1b","nd2c",1),("swb3","nd2b","nd2c",0),("swb4","nd2b","nd1c",1)]
# merged fold: nd1a=nd1b=nf1 (wire), single cross nf->nd_c
M_SW  = [("swm1","nd1a","nd1c",0),("swm2","nd1a","nd2c",1),("swm3","nd2a","nd2c",0),("swm4","nd2a","nd1c",1)]

def tg(name,a,b,ph,wn,wp,gates=("chop","chop_b")):
    g,gb = gates[ph],gates[1-ph]
    return (f"X{name}n {a} {g} {b} vss nfet_03v3 w={wn}u l=0.5u m=1 par=1\n"
            f"X{name}p {a} {gb} {b} vdd pfet_03v3 w={wp}u l=0.5u m=1 par=1\n")
def nmos(name,a,b,ph,w,gates=("chbr","chbr_b"),dummy=0.0):
    s = f"X{name}n {a} {gates[ph]} {b} vss nfet_03v3 w={w}u l=0.5u m=1 par=1\n"
    if dummy:  # half-size dummy, s=d=cascode-side node b, gate opposite phase
        s += f"X{name}d {b} {gates[1-ph]} {b} vss nfet_03v3 w={dummy}u l=0.5u m=1 par=1\n"
    return s
def ideal(name,a,b,ph,gates=("chop","chop_b")):
    return f"S{name} {a} {b} {gates[ph]} 0 swchop\n"

def switch_net(spec):
    """spec: dict inp=..., br=... ; returns netlist text replacing all 12 ideal switches.
    inp: ideal|tg20/40|tg5/10|tg3/6|tg2/4   (wn/wp)
    br : ideal|tg20/40|tg5/10|nmosW|nmosWd(dummy W/2)|merged_nmosW|merged_nmosWd|
         merged_tgW/2W|aonly_nmosW (b wired direct, a swapped)"""
    out = []
    inp = spec.get("inp","ideal"); br = spec.get("br","ideal")
    if inp == "ideal":
        out += [ideal(n,a,b,p) for n,a,b,p in IN_SW]
    else:
        wn,wp = [float(x) for x in inp[2:].split("/")]
        out += [tg(n,a,b,p,wn,wp) for n,a,b,p in IN_SW]
    if br == "ideal":
        out += [ideal(n,a,b,p,("chbr","chbr_b")) for n,a,b,p in A_SW+B_SW]
    elif br.startswith("tg"):
        wn,wp = [float(x) for x in br[2:].split("/")]
        out += [tg(n,a,b,p,wn,wp,("chbr","chbr_b")) for n,a,b,p in A_SW+B_SW]
    elif br == "merged_ideal":
        out += ["Rnf1 nd1a nd1b 0.01\n","Rnf2 nd2a nd2b 0.01\n"]
        out += [ideal(n,a,b,p,("chbr","chbr_b")) for n,a,b,p in M_SW]
    elif br.startswith("merged_tg"):
        wn = float(br[len("merged_tg"):])
        out += ["Rnf1 nd1a nd1b 0.01\n","Rnf2 nd2a nd2b 0.01\n"]
        out += [tg(n,a,b,p,wn,2*wn,("chbr","chbr_b")) for n,a,b,p in M_SW]
    elif br.startswith("merged_nmos"):
        rest = br[len("merged_nmos"):]
        dum = rest.endswith("d"); w = float(rest.rstrip("d"))
        out += ["Rnf1 nd1a nd1b 0.01\n","Rnf2 nd2a nd2b 0.01\n"]
        out += [nmos(n,a,b,p,w,dummy=w/2 if dum else 0) for n,a,b,p in M_SW]
    elif br.startswith("aonly_nmos"):
        w = float(br[len("aonly_nmos"):])
        out += ["Rwb1 nd1b nd1c 0.01\n","Rwb2 nd2b nd2c 0.01\n"]
        out += [nmos(n,a,b,p,w) for n,a,b,p in A_SW]
    elif br.startswith("nmos"):
        rest = br[len("nmos"):]
        dum = rest.endswith("d"); w = float(rest.rstrip("d"))
        out += [nmos(n,a,b,p,w,dummy=w/2 if dum else 0) for n,a,b,p in A_SW+B_SW]
    else:
        raise ValueError(br)
    return "".join(out)

def pwl_pair(lo, hi, edge_ns, gap_ns, tstop_ns=14648.437, ctr_ns=CTR_NS):
    """phase0 starts hi. Transition centres ctr+k*H. Outgoing edge ends
    ctr-gap/2, incoming starts ctr+gap/2 (gap<0 = overlap)."""
    pts = {0:[(0,hi)], 1:[(0,lo)]}
    k = 0
    while True:
        c = ctr_ns + k*H_NS
        if c - abs(gap_ns)/2 - edge_ns > tstop_ns: break
        out_ph = k % 2; in_ph = 1-out_ph
        t_out0 = c - gap_ns/2 - edge_ns; t_out1 = c - gap_ns/2
        t_in0  = c + gap_ns/2;          t_in1  = c + gap_ns/2 + edge_ns
        pts[out_ph] += [(t_out0,hi),(t_out1,lo)]
        pts[in_ph]  += [(t_in0,lo),(t_in1,hi)]
        k += 1
    for ph in (0,1):
        pts[ph].append((tstop_ns, pts[ph][-1][1]))
        # enforce strictly increasing times
        clean = []
        for tt,v in pts[ph]:
            if clean and tt <= clean[-1][0]: tt = clean[-1][0]+0.001
            clean.append((tt,v))
        pts[ph] = clean
    f = lambda p: "PWL("+" ".join(f"{t:.3f}n {v:g}" for t,v in p)+")"
    return f(pts[0]), f(pts[1])

def chop_run(name, corner_key, spec, kind="chop"):
    """spec keys: inp, br, ron (ideal ron), edge_ns, gap_ns,
    br_swing=(lo,hi) default (0,vdd), in_swing default (0,vdd),
    br_ctr_offset_ns (bottom-plate timing shift of branch chop vs input)"""
    corner, temp, vdd = CORNERS[corner_key]
    body = BASE.replace("chop_tt27_inI2dnb21k", name)
    body = body.replace("/smrecovery011/analog/decks/", "/mission014/chopper/decks/")
    body = re.sub(r"(\.lib \S+) typical", rf"\1 {corner}", body)
    body = re.sub(r"\.options temp=27", f".options temp={temp}", body)
    body = re.sub(r"Vdd vdd 0 [\d.]+", f"Vdd vdd 0 {vdd}", body)
    # OTA subckt: add branch-gate ports; remove 12 ideal switches; insert new net
    body = body.replace(".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b",
                        ".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b")
    for line in re.findall(r"(?:Swi|Swa|Swb)\d .*swchop\n", body):
        body = body.replace(line, "", 1)
    if spec.get("ron"):
        body = body.replace("ron=100", f"ron={spec['ron']:g}", 1)
    body = body.replace(".ends ota_chop", switch_net(spec) + ".ends ota_chop", 1)
    body = body.replace("Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b ota_chop",
                        "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b chbr chbr_b ota_chop")
    # replace chop PWL sources with generated (input + branch, own swing/timing)
    edge = spec.get("edge_ns",2); gap = spec.get("gap_ns",18)
    ilo,ihi = spec.get("in_swing",(0,vdd)); blo,bhi = spec.get("br_swing",(0,vdd))
    ip,ipb = pwl_pair(ilo,ihi,spec.get("in_edge_ns",edge),spec.get("in_gap_ns",gap),ctr_ns=CTR_NS+spec.get("in_ctr_offset_ns",0))
    bp,bpb = pwl_pair(blo,bhi,spec.get("br_edge_ns",edge),spec.get("br_gap_ns",gap),
                      ctr_ns=CTR_NS+spec.get("br_ctr_offset_ns",0))
    body = re.sub(r"(?m)^Vchop chop 0 PWL\(.*\)$", f"Vchop chop 0 {ip}", body)
    body = re.sub(r"(?m)^Vchopb chop_b 0 PWL\(.*\)$",
                  f"Vchopb chop_b 0 {ipb}\nVchbr chbr 0 {bp}\nVchbrb chbr_b 0 {bpb}", body)
    rc, out = run_ngspice(name, body, kind)
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd,
               spec={k:(list(v) if isinstance(v,tuple) else v) for k,v in spec.items()}, rc=rc)
    mm = re.findall(r"(i\(vdd\)|v\(out\)|v\(nb_cascn\))\s*=\s*([-0-9.e+]+)", out)
    res["op"] = {k:float(v) for k,v in mm}
    if "i(vdd)" in res["op"]:
        res["power_op_mW"] = round(-res["op"]["i(vdd)"]*vdd*1e3,4)
    try:
        res.update(chop_extract(HERE/"decks"/f"{name}.raw"))
        if "idd_tran_mean_uA" in res:
            res["power_tran_mW"] = round(res["idd_tran_mean_uA"]*vdd/1000,4)
    except Exception as e:
        res["parse_error"] = repr(e)
    p = HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    print(json.dumps({k:res.get(k) for k in
          ("name","D_pair_mean_uv","gate500_pass","ripple_pk_mv","asym_mean_mV",
           "power_tran_mW","nd1c_minmax_V","nd1a_minmax_V","fold_plateau_V","casc_plateau_V")}), flush=True)
    return res

# ---------------- batches (run in order, inspect between) ----------------
# Ablation tt: isolate input vs branch, Ron-only, overlap, slow edge, reduced swing
ABL = [
 ("abl_tt_inMOS",   "tt27", dict(inp="tg20/40", br="ideal")),
 ("abl_tt_brMOS",   "tt27", dict(inp="ideal",   br="tg20/40")),
 ("abl_tt_ron1k",   "tt27", dict(inp="ideal",   br="ideal", ron=1000)),
 ("abl_tt_overlap", "tt27", dict(inp="tg20/40", br="tg20/40", gap_ns=-20)),
 ("abl_tt_slowedge","tt27", dict(inp="tg20/40", br="tg20/40", edge_ns=20, gap_ns=2)),
 ("abl_tt_brswing18","tt27",dict(inp="tg20/40", br="tg20/40", br_swing=(0,1.8))),
]
# Candidates tt screen
CAND = [
 # C1 merged fold (4 branch sw, net fold current only in nonoverlap) + NMOS w3 + small input TG, gap5
 ("cand_tt_C1_mergN3", "tt27", dict(inp="tg3/6", br="merged_nmos3", gap_ns=5)),
 # C2 merged + level-shifted branch swing 0-1.8, NMOS w5 (Ron comp), gap5
 ("cand_tt_C2_mergN5s18","tt27",dict(inp="tg3/6", br="merged_nmos5", gap_ns=5, br_swing=(0,1.8))),
 # C3 merged NMOS w6 + half-size dummy compensation, gap5
 ("cand_tt_C3_mergN6dum","tt27",dict(inp="tg3/6", br="merged_nmos6d", gap_ns=5)),
 # C4 non-merged control: NMOS-only w2 branch (8 sw) + tg2/4 input, gap5
 ("cand_tt_C4_nmos2",  "tt27", dict(inp="tg2/4", br="nmos2", gap_ns=5)),
 # C5 a-only swap (mnf wired direct), NMOS w3, input tg3/6, gap5
 ("cand_tt_C5_aonlyN3","tt27", dict(inp="tg3/6", br="aonly_nmos3", gap_ns=5)),
 # C6 merged NMOS w3 + overlap make-before-break gap-10
 ("cand_tt_C6_mergN3ov","tt27",dict(inp="tg3/6", br="merged_nmos3", gap_ns=-10)),
]
BATCHES = {"abl":ABL, "cand":CAND}

if __name__ == "__main__":
    batch = sys.argv[1]
    if batch in BATCHES:
        results = [chop_run(n,c,s,kind=batch) for n,c,s in BATCHES[batch]]
        (HERE/f"results_{batch}.json").write_text(json.dumps(results, indent=1))
    else:  # ad-hoc: name corner json-spec
        name, corner, spec = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
        for k in ("br_swing","in_swing"):
            if k in spec: spec[k] = tuple(spec[k])
        res = chop_run(name, corner, spec, kind="adhoc")
        p = HERE/"results_adhoc.json"
        prev = json.loads(p.read_text()) if p.exists() else []
        prev.append(res); p.write_text(json.dumps(prev, indent=1))
    print("ledger", len(ledger_load()), "/", CAP)
