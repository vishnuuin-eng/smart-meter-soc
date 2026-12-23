#!/usr/bin/env python3
"""MISSION016 chopper workstream A: fold-excursion mitigation + rating disposition.
Candidate = Mission015 Rnb45k, branch merged NMOS w3 swing0-1.6 gap5, inp tg2/2
edge30 gap2, mpc m24, mpref/mpout m6, branch chop delayed +offset vs input.
Hard cap 18 ngspice decks, all counted incl invalid/reruns. No push, no zip.
Extraction: D/ripple/power identical to 015; plus fold excursion max + time
above thresholds, settled fold plateau sampled mid-way between branch
transition and next input transition (015 fixed sample landed in mismatch
window at ff), and max |Vg-Va|,|Vg-Vb|,|Va-Vb| over settled cycles
(t in 4T..11T, T=1220.7031ns) for branch switches, mnf, mp1/2, mnc, mpc."""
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
H_NS = 1220.7031
CTR_NS = H_NS - 27.0
CAND = dict(inp="tg2/2", in_edge_ns=30, in_gap_ns=2, br="merged_nmos3", gap_ns=5,
            br_swing=(0,1.6), rnb_k=45, mpc_m=24, mpref_m=6)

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

# device terminal triples (a, gate, b) using saved node names; '0' = gnd, 'vdd' const
DEVICES = {
 "swm1_br": ("v(xota.nd1a)","v(chbr)","v(xota.nd1c)"),
 "swm2_br": ("v(xota.nd1a)","v(chbr_b)","v(xota.nd2c)"),
 "swm3_br": ("v(xota.nd2a)","v(chbr)","v(xota.nd2c)"),
 "swm4_br": ("v(xota.nd2a)","v(chbr_b)","v(xota.nd1c)"),
 "mnf1": ("v(xota.nd1a)","v(pb_fold_in)","0"),
 "mnf2": ("v(xota.nd2a)","v(pb_fold_in)","0"),
 "mp1": ("v(xota.nt)","v(xota.g1)","v(xota.nd1a)"),
 "mp2": ("v(xota.nt)","v(xota.g2)","v(xota.nd2a)"),
 "mnc1": ("v(xota.na)","v(nb_cascn)","v(xota.nd1c)"),
 "mnc2": ("v(out)","v(nb_cascn)","v(xota.nd2c)"),
 "mpc1": ("v(xota.nb)","v(xota.na)","v(xota.na)"),
 "mpc2": ("v(xota.no)","v(xota.na)","v(out)"),
 "mpref": ("vdd","v(xota.nb)","v(xota.nb)"),
 "mpout": ("vdd","v(xota.nb)","v(xota.no)"),
 "mtail": ("vdd","v(pb_tail_in)","v(xota.nt)"),
}

def chop_extract(raw, offset_ns, vdd):
    names, arr = parse_raw(raw); idx = {n:i for i,n in enumerate(names)}; t = arr[:,0]
    at = lambda node,ts: float(np.interp(ts,t,arr[:,idx[node]]))
    T = H_NS*1e-9
    vs = [at("v(out)", n*T+1140e-9) for n in range(12)]
    dx = [(x-0.2*math.copysign(1,x))*1e6 for x in np.diff(vs)[3:]]
    pair = [(dx[i]+dx[i+1])/2 for i in range(0,8,2)]
    asym = [(at("v(xota.nd1c)",(H_NS-38+k*H_NS)*1e-9-5e-9)
             -at("v(xota.nd2c)",(H_NS-38+k*H_NS)*1e-9-5e-9))*1e3 for k in range(2,6)]
    m = (t>4*T)&(t<11*T); tm = t[m]
    nb = arr[m,idx["v(nb_cascn)"]]
    res = dict(pair_avg_uv=[round(x,2) for x in pair],
        D_pair_mean_uv=round(sum(pair)/len(pair),2),
        gate500_pass=bool(abs(sum(pair)/len(pair))<=500),
        ripple_pk_mv=round(max(abs(dx[i]-pair[i//2]) for i in range(8))/1000.0,4),
        asym_mean_mV=round(sum(asym)/len(asym),4),
        nb_mean_V=round(float(nb.mean()),4),
        nb_pkpk_mV=round(float((nb.max()-nb.min())*1000),1))
    for nd in ("nd1c","nd2c","nd1a","nd2a","nt","na","no","nb","g1","g2"):
        v = arr[m,idx[f"v(xota.{nd})"]]
        res[f"{nd}_minmax_V"] = [round(float(v.min()),3), round(float(v.max()),3)]
    # fold excursion: max + mean ns/cycle above thresholds (settled window = 7 cycles)
    dt = np.gradient(tm)
    for nd in ("nd1a","nd2a"):
        v = arr[m,idx[f"v(xota.{nd})"]]
        res[f"{nd}_excursion_max_V"] = round(float(v.max()),4)
        for th in (1.0,2.0,3.0,3.3):
            res[f"{nd}_ns_per_cycle_above_{th:g}V"] = round(float(dt[v>th].sum()*1e9/7),2)
    res["fold_excursion_max_V"] = max(res["nd1a_excursion_max_V"], res["nd2a_excursion_max_V"])
    # settled plateau: midway between branch transition (CTR+offset+kH) and
    # next input transition (CTR+(k+1)H); also pre-input sample CTR-80ns+kH
    plat, plat_pre, platc = [], [], []
    for k in range(5,11):
        ts = (CTR_NS + offset_ns + (H_NS-offset_ns)/2 + k*H_NS)*1e-9
        plat += [at("v(xota.nd1a)",ts), at("v(xota.nd2a)",ts)]
        platc += [at("v(xota.nd1c)",ts), at("v(xota.nd2c)",ts)]
        tsp = (CTR_NS - 80 + k*H_NS)*1e-9
        plat_pre += [at("v(xota.nd1a)",tsp), at("v(xota.nd2a)",tsp)]
    res["fold_plateau_V"]=[round(min(plat),4),round(sum(plat)/len(plat),4),round(max(plat),4)]
    res["fold_preinput_V"]=[round(min(plat_pre),4),round(sum(plat_pre)/len(plat_pre),4),round(max(plat_pre),4)]
    res["casc_plateau_V"]=[round(min(platc),4),round(sum(platc)/len(platc),4),round(max(platc),4)]
    # terminal stress per device over settled window
    def node_arr(n):
        if n == "0": return np.zeros_like(tm)
        if n == "vdd": return np.full_like(tm, vdd)
        return arr[m,idx[n]]
    stress = {}
    for dev,(a,g,b) in DEVICES.items():
        va,vg,vb = node_arr(a),node_arr(g),node_arr(b)
        stress[dev] = dict(
            max_abs_Vg_a=round(float(np.abs(vg-va).max()),3),
            max_abs_Vg_b=round(float(np.abs(vg-vb).max()),3),
            max_abs_Va_b=round(float(np.abs(va-vb).max()),3))
    res["terminal_stress_V"] = stress
    res["branch_switch_max_abs_Vgd_V"] = max(max(stress[d]["max_abs_Vg_a"],stress[d]["max_abs_Vg_b"])
                                             for d in stress if d.endswith("_br"))
    res["branch_switch_max_abs_Vds_V"] = max(stress[d]["max_abs_Va_b"] for d in stress if d.endswith("_br"))
    res["all_device_max_abs_Vg_term_V"] = max(max(s["max_abs_Vg_a"],s["max_abs_Vg_b"]) for s in stress.values())
    res["all_device_max_abs_Va_b_V"] = max(s["max_abs_Va_b"] for s in stress.values())
    # mp drain-body forward proxy: fold - nt (pfet body = nt)
    res["mp_drain_minus_body_max_V"] = round(float(max(
        (arr[m,idx["v(xota.nd1a)"]]-arr[m,idx["v(xota.nt)"]]).max(),
        (arr[m,idx["v(xota.nd2a)"]]-arr[m,idx["v(xota.nt)"]]).max())),3)
    if "i(vdd)" in idx:
        res["idd_tran_mean_uA"] = round(float(-arr[m,idx["i(vdd)"]].mean()*1e6),2)
    return res

IN_SW = [("swi1","inp","g1",0),("swi2","inn","g1",1),("swi3","inn","g2",0),("swi4","inp","g2",1)]
M_SW  = [("swm1","nd1a","nd1c",0),("swm2","nd1a","nd2c",1),("swm3","nd2a","nd2c",0),("swm4","nd2a","nd1c",1)]

def switch_net(spec):
    out = []
    wn,wp = [float(x) for x in spec["inp"][2:].split("/")]
    for n,a,b,p in IN_SW:
        g,gb = ("chop","chop_b")[p],("chop","chop_b")[1-p]
        out.append(f"X{n}n {a} {g} {b} vss nfet_03v3 w={wn}u l=0.5u m=1 par=1\n")
        out.append(f"X{n}p {a} {gb} {b} vdd pfet_03v3 w={wp}u l=0.5u m=1 par=1\n")
    w = float(spec["br"][len("merged_nmos"):])
    out += ["Rnf1 nd1a nd1b 0.01\n","Rnf2 nd2a nd2b 0.01\n"]
    for n,a,b,p in M_SW:
        g = ("chbr","chbr_b")[p]
        out.append(f"X{n}n {a} {g} {b} vss nfet_03v3 w={w}u l=0.5u m=1 par=1\n")
    # optional mitigation devices on fold nodes nd1a/nd2a
    mit = spec.get("mitigation")
    if mit:
        kind = mit["kind"]
        if kind == "diode_stack":  # n diode NMOS in series fold->gnd, each w/l
            n,wc,lc = mit["n"],mit["w"],mit.get("l",0.5)
            for side,nd in (("a","nd1a"),("b","nd2a")):
                prev = nd
                for i in range(n):
                    nxt = "vss" if i == n-1 else f"cl{side}{i}"
                    out.append(f"Xcl{side}{i} {prev} {prev} {nxt} vss nfet_03v3 w={wc}u l={lc}u m=1 par=1\n")
                    prev = nxt
        elif kind == "fold_cap":
            for side,nd in (("a","nd1a"),("b","nd2a")):
                out.append(f"Cfold{side} {nd} vss {mit['pf']:g}p\n")
        elif kind == "diode_stack_cap":
            n,wc,lc = mit["n"],mit["w"],mit.get("l",0.5)
            for side,nd in (("a","nd1a"),("b","nd2a")):
                prev = nd
                for i in range(n):
                    nxt = "vss" if i == n-1 else f"cl{side}{i}"
                    out.append(f"Xcl{side}{i} {prev} {prev} {nxt} vss nfet_03v3 w={wc}u l={lc}u m=1 par=1\n")
                    prev = nxt
                out.append(f"Cfold{side} {nd} vss {mit['pf']:g}p\n")
        else:
            raise ValueError(kind)
    return "".join(out)

def pwl_pair(lo, hi, edge_ns, gap_ns, tstop_ns=14648.437, ctr_ns=CTR_NS):
    pts = {0:[(0,hi)], 1:[(0,lo)]}
    k = 0
    while True:
        c = ctr_ns + k*H_NS
        if c - abs(gap_ns)/2 - edge_ns > tstop_ns: break
        out_ph = k % 2; in_ph = 1-out_ph
        pts[out_ph] += [(c-gap_ns/2-edge_ns,hi),(c-gap_ns/2,lo)]
        pts[in_ph]  += [(c+gap_ns/2,lo),(c+gap_ns/2+edge_ns,hi)]
        k += 1
    for ph in (0,1):
        pts[ph].append((tstop_ns, pts[ph][-1][1]))
        clean = []
        for tt,v in pts[ph]:
            if clean and tt <= clean[-1][0]: tt = clean[-1][0]+0.001
            clean.append((tt,v))
        pts[ph] = clean
    f = lambda p: "PWL("+" ".join(f"{t:.3f}n {v:g}" for t,v in p)+")"
    return f(pts[0]), f(pts[1])

def chop_run(name, corner_key, spec, kind="chop"):
    corner, temp, vdd = CORNERS[corner_key]
    body = BASE.replace("chop_tt27_inI2dnb21k", name)
    body = body.replace("/smrecovery011/analog/decks/", "/mission016/chopper/decks/")
    body = re.sub(r"(\.lib \S+) typical", rf"\1 {corner}", body)
    body = re.sub(r"\.options temp=27", f".options temp={temp}", body)
    body = re.sub(r"Vdd vdd 0 [\d.]+", f"Vdd vdd 0 {vdd}", body)
    body = body.replace("Rnb nb_cascn nx 21k", f"Rnb nb_cascn nx {spec['rnb_k']:g}k", 1)
    for old,new in [
        ("Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m=12 par=12",
         f"Xmpc1 na na nb nb pfet_03v3 w=10u l=4u m={spec['mpc_m']:g} par={spec['mpc_m']:g}"),
        ("Xmpc2 out na no no pfet_03v3 w=10u l=4u m=12 par=12",
         f"Xmpc2 out na no no pfet_03v3 w=10u l=4u m={spec['mpc_m']:g} par={spec['mpc_m']:g}"),
        ("Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m=3 par=3",
         f"Xmpref nb nb vdd vdd pfet_03v3 w=10u l=2u m={spec['mpref_m']:g} par={spec['mpref_m']:g}"),
        ("Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m=3 par=3",
         f"Xmpout no nb vdd vdd pfet_03v3 w=10u l=2u m={spec['mpref_m']:g} par={spec['mpref_m']:g}")]:
        assert old in body, old
        body = body.replace(old, new, 1)
    body = body.replace(".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b",
                        ".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b")
    for line in re.findall(r"(?:Swi|Swa|Swb)\d .*swchop\n", body):
        body = body.replace(line, "", 1)
    body = body.replace(".ends ota_chop", switch_net(spec) + ".ends ota_chop", 1)
    body = body.replace("Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b ota_chop",
                        "Xota vcm n1 out vdd 0 pb_tail_in pb_fold_in nb_cascn chop chop_b chbr chbr_b ota_chop")
    ilo,ihi = spec.get("in_swing",(0,vdd)); blo,bhi = spec["br_swing"]
    ip,ipb = pwl_pair(ilo,ihi,spec["in_edge_ns"],spec["in_gap_ns"])
    bp,bpb = pwl_pair(blo,bhi,2,spec["gap_ns"],
                      ctr_ns=CTR_NS+spec.get("br_ctr_offset_ns",0))
    body = re.sub(r"(?m)^Vchop chop 0 PWL\(.*\)$", f"Vchop chop 0 {ip}", body)
    body = re.sub(r"(?m)^Vchopb chop_b 0 PWL\(.*\)$",
                  f"Vchopb chop_b 0 {ipb}\nVchbr chbr 0 {bp}\nVchbrb chbr_b 0 {bpb}", body)
    # widen saved nodes for terminal-stress extraction
    body = re.sub(r"(?m)^write \S+ .*$",
        f"write {HERE}/decks/{name}.raw i(vdd) v(out) v(n1) v(nb_cascn) "
        "v(xota.nd1a) v(xota.nd2a) v(xota.nd1c) v(xota.nd2c) v(xota.g1) v(xota.g2) "
        "v(xota.nt) v(xota.na) v(xota.no) v(xota.nb) v(pb_fold_in) v(pb_tail_in) "
        "v(chop) v(chop_b) v(chbr) v(chbr_b)", body)
    rc, out = run_ngspice(name, body, kind)
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd,
               spec={k:(list(v) if isinstance(v,tuple) else v) for k,v in spec.items()}, rc=rc)
    mm = re.findall(r"(i\(vdd\)|v\(out\)|v\(nb_cascn\))\s*=\s*([-0-9.e+]+)", out)
    res["op"] = {k:float(v) for k,v in mm}
    if "i(vdd)" in res["op"]:
        res["power_op_mW"] = round(-res["op"]["i(vdd)"]*vdd*1e3,4)
    try:
        res.update(chop_extract(HERE/"decks"/f"{name}.raw",
                                spec.get("br_ctr_offset_ns",0), vdd))
        if "idd_tran_mean_uA" in res:
            res["power_tran_mW"] = round(res["idd_tran_mean_uA"]*vdd/1000,4)
    except Exception as e:
        res["parse_error"] = repr(e)
    p = HERE/"decks"/f"{name}.raw"
    if p.exists(): p.unlink()
    print(json.dumps({k:res.get(k) for k in
          ("name","D_pair_mean_uv","gate500_pass","fold_excursion_max_V",
           "branch_switch_max_abs_Vgd_V","branch_switch_max_abs_Vds_V",
           "mp_drain_minus_body_max_V","fold_plateau_V","ripple_pk_mv",
           "power_tran_mW","parse_error")}), flush=True)
    return res

def save_results(new):
    p = HERE/"results.json"
    prev = json.loads(p.read_text()) if p.exists() else []
    if isinstance(prev, dict): prev = prev.get("results",[])
    prev += new
    p.write_text(json.dumps(prev, indent=1))

if __name__ == "__main__":
    batch = sys.argv[1]
    if batch == "sweep":
        # offsets {50,100,150,200,300} x {ffm40, ssm40} = 10 decks
        out = []
        for corner in ("ffm40","ssm40"):
            for off in (50,100,150,200,300):
                spec = dict(CAND, br_ctr_offset_ns=off)
                out.append(chop_run(f"off{off}_{corner}", corner, spec, kind="offset_sweep"))
                save_results(out[-1:])
        print("ledger", len(ledger_load()), "/", CAP)
    elif batch == "one":
        name, corner, specj = sys.argv[2], sys.argv[3], json.loads(sys.argv[4])
        spec = dict(CAND); spec.update(specj)
        if "br_swing" in spec: spec["br_swing"] = tuple(spec["br_swing"])
        res = chop_run(name, corner, spec, kind="mitigation")
        save_results([res])
        print("ledger", len(ledger_load()), "/", CAP)
    else:
        raise SystemExit(f"unknown batch {batch}")
