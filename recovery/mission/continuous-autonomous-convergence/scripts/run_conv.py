#!/usr/bin/env python3
"""Autonomous convergence workstream A: SCR/follower decks, cap 24.
Pre-registered in ../DESIGN.md. Ledger pre-incremented; every ngspice
invocation counts incl failures; no identical retry (deck name unique).
Usage: run_conv.py DECK [DECK...]   (sequential, stops on cap)
"""
import json, os, re, subprocess, sys, time, hashlib, bisect

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MISSION = os.path.dirname(ROOT)
DECKS = os.path.join(ROOT, "decks"); LOGS = os.path.join(ROOT, "logs")
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
LEDGER = os.path.join(ROOT, "ledger.json"); RESULTS = os.path.join(ROOT, "results.json")
CAP = 24
NGSPICE = "/usr/bin/ngspice"

# DUT subckts verbatim from archived UG19 deck (F5 bias_x + ota_x)
_arch = open(os.path.join(MISSION, "continuous-ug19-exec/decks/ug_F5_hot_im05_gearT2.spice")).read()
_i = _arch.index(".subckt bias_x"); _j = _arch.index(".ends ota_x") + len(".ends ota_x")
SUBCKTS = _arch[_i:_j]

TOL = {
    "TOL2": (".options reltol=3e-6 abstol=3e-13 vntol=3e-8", "0.05n"),
    "TOL2gear": (".options reltol=3e-6 abstol=3e-13 vntol=3e-8 method=gear", "0.05n"),
    "TOL1": (".options reltol=1e-5 abstol=1e-12 vntol=1e-7", "0.1n"),
    "default": ("", "0.5n"),
    "TOL2_maxstep01": (".options reltol=3e-6 abstol=3e-13 vntol=3e-8", "0.1n"),
    "TOL2_reltol1e5": (".options reltol=1e-5 abstol=3e-13 vntol=3e-8", "0.05n"),
    "TOL2_vntol1e7": (".options reltol=3e-6 abstol=3e-13 vntol=1e-7", "0.05n"),
    "TOL2_abstol1e12": (".options reltol=3e-6 abstol=1e-12 vntol=3e-8", "0.05n"),
    "TOL2_gmin": (".options reltol=3e-6 abstol=3e-13 vntol=3e-8 gmin=1e-10", "0.05n"),
    "TOL2_gshunt": (".options reltol=3e-6 abstol=3e-13 vntol=3e-8 gshunt=1e-11", "0.05n"),
}

# SCR timing (ns): phi2 preamble 0-524, phi1 600-1134, phi2 1210-3810
PHI2_START = 1210.0
IC_SCR = ("v(out)=1.33195083 v(n1)=1.64967420 v(ns)=1.65 v(nd)=1.65 "
          "v(nb1)=1.64967420 v(nb_cascn)=1.91676225 v(pb_fold)=0.73877566 "
          "v(pb_tail)=2.60202989 v(pb_cascp)=1.93054546 v(xota.na)=2.09490163 "
          "v(xota.nd1)=1.34138000 v(xota.nd2)=1.26731650 v(xota.nb)=2.80544663 "
          "v(xota.no)=2.80498951 v(xota.nt)=2.41624350 v(xbg.nx)=1.0 v(xbg.px)=2.6")
IC_FOL = ("v(out)=1.45 v(nb_cascn)=1.91676225 v(pb_fold)=0.73877566 "
          "v(pb_tail)=2.60202989 v(pb_cascp)=1.93054546 v(xota.na)=2.09462929 "
          "v(xota.nd1)=1.34127264 v(xota.nd2)=1.34050411 v(xota.nb)=2.80529303 "
          "v(xota.no)=2.80499788 v(xota.nt)=2.41620820 v(xbg.nx)=1.0 v(xbg.px)=2.6")
SAVE_SCR = ("v(out) v(n1) v(nb_cascn) v(pb_fold) v(pb_tail) v(pb_cascp) "
            "v(xota.nd1) v(xota.nd2) v(xota.na) v(xota.nb) v(xota.no) v(xota.nt) "
            "v(ns) v(nd) v(nb1) v(phi1) v(phi2) v(vin) v(xbg.nx) v(xbg.px)")
SAVE_FOL = ("v(out) v(inp) v(nb_cascn) v(pb_fold) v(pb_tail) "
            "v(xota.nd1) v(xota.nd2) v(xota.na) v(xota.nb) v(xota.no) v(xota.nt)")


def hdr(name, tol):
    opts, maxstep = TOL[tol]
    return (f"{name}\n"
            ".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
            ".lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice ff\n"
            ".options temp=125\n" + (opts + "\n" if opts else "") + SUBCKTS + "\n"
            "Vdd vdd 0 3.6\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n"), maxstep


def scr_deck(name, tol="TOL2", vinj_mv=-0.5, vin="exact", vh=0.05,
             clock_edge=2.0, extra="", cycles=1):
    """State-initialised single/multi-cycle SC restart. cycles>1 repeats
    phi1/phi2/Vin pattern after the first cycle (period 3286 ns)."""
    h, maxstep = hdr(name, tol)
    e = clock_edge
    phi1_pts = ["0 0"]; phi2_pts = ["0 3.3", f"524n 3.3", f"{524+e:g}n 0"]
    vin_pts = []
    # first Vin level / step
    vin_timing = {"exact": (0.0, 1.0), "stagger": (-200.0, 1.0),
                  "ramp50": (-25.0, 50.0), "frozen": (0.0, 1.0)}
    if vin == "const_vcm":
        vin_pts = ["0 1.65"]
    elif vin in vin_timing:
        off, ramp = vin_timing[vin]
        vin_pts = ["0 1.25", f"{600+off:g}n 1.25", f"{600+off+ramp:g}n 2.05"]
    else:
        raise ValueError(vin)
    t_phi1 = 600.0
    for c in range(cycles):
        base = t_phi1 + c * 3286.0
        phi1_pts += [f"{base:g}n 0", f"{base+e:g}n 3.3",
                     f"{base+534:g}n 3.3", f"{base+534+e:g}n 0"]
        phi2_pts += [f"{base+610:g}n 0", f"{base+610+e:g}n 3.3"]
        if c < cycles - 1:
            phi2_pts += [f"{base+610+2600:g}n 3.3", f"{base+610+2600+e:g}n 0"]
            # Vin toggles back at next phi1 (exact timing for repeat cycles)
            lvl_hi = (c % 2 == 0)
            off, ramp = vin_timing.get(vin, (0.0, 1.0))
            vin_pts += [f"{base+3286+off:g}n {2.05 if lvl_hi else 1.25}",
                        f"{base+3286+off+ramp:g}n {1.25 if lvl_hi else 2.05}"]
    tstop = t_phi1 + (cycles - 1) * 3286.0 + 610 + 2600 + 50
    phi1_pts.append(f"{tstop:g}n 0"); phi2_pts.append(f"{tstop:g}n 3.3")
    vin_pts.append(f"{tstop:g}n {vin_pts[-1].split()[1]}")
    if vin == "frozen":
        clocks = "Vphi1 phi1 0 0\nVphi2 phi2 0 3.3\n"
    else:
        clocks = (f"Vphi1 phi1 0 PWL({' '.join(phi1_pts)})\n"
                  f"Vphi2 phi2 0 PWL({' '.join(phi2_pts)})\n")
    body = h + f"""* SCR F5_hot ff125 V3.6 vinj={vinj_mv}mV vin={vin} vh={vh} clock_edge={e}n cycles={cycles}
Vcm vcm 0 1.65
Vinj inp_ota vcm {vinj_mv*1e-3:.9g}
Xota inp_ota n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cs ns nb1 2p
Cd nd nb1 2p
Cf out n1 4p
Cl out 0 1p
.model swmod sw(vt=0.5 vh={vh:g} ron=20 roff=1e10)
S1 ns vin phi1 0 swmod
S2 ns vcm phi2 0 swmod
S3 nb1 vcm phi1 0 swmod
S1d nd vdac phi1 0 swmod
S2d nd vcm phi2 0 swmod
S4 nb1 n1 phi2 0 swmod
Srst out n1 rst 0 swmod
Vin vin 0 PWL({' '.join(vin_pts)})
Vdac vdac 0 1.65
{clocks}Vrst rst 0 0
{extra}.ic {IC_SCR}
.tran 0.5n {tstop:g}n 0 {maxstep} uic
.control
set numdgt=10
run
set filetype=ascii
write {DECKS}/{name}.raw {SAVE_SCR}
.endc
.end
"""
    return body


def follower_deck(name, tol="TOL2", ramp_ns=10.0):
    h, maxstep = hdr(name, tol)
    return h + f"""* follower F5_hot ff125 V3.6 inp 1.45->1.85 ramp{ramp_ns:g}n Cl5p
Vinp inp 0 PWL(0 1.45 600n 1.45 {600+ramp_ns:g}n 1.85 3860n 1.85)
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 5p
.ic {IC_FOL}
.tran 0.5n 3860n 0 {maxstep} uic
.control
set numdgt=10
run
set filetype=ascii
write {DECKS}/{name}.raw {SAVE_FOL}
.endc
.end
"""


DECKS_DEF = {
    # Stage A
    "a1_follower_step10n": lambda n: follower_deck(n),
    "a2_scr_exact": lambda n: scr_deck(n),
    "a3_scr_stagger": lambda n: scr_deck(n, vin="stagger"),
    "a4_scr_ramp50": lambda n: scr_deck(n, vin="ramp50"),
    # Stage B ablations (diagnostic)
    "b1_scr_stiff_pbfold": lambda n: scr_deck(n, extra="Vpbf pb_fold 0 0.73877566\n"),
    "b2_scr_cpb10p": lambda n: scr_deck(n, extra="Cpb pb_fold 0 10p\n"),
    "b3_scr_clocksonly": lambda n: scr_deck(n, vin="const_vcm"),
    "b4_scr_vinonly": lambda n: scr_deck(n, vin="frozen"),
    "b5_scr_vh02": lambda n: scr_deck(n, vh=0.2),
    "b6_scr_clock20n": lambda n: scr_deck(n, clock_edge=20.0),
    "b7_scr_gmin1e10": lambda n: scr_deck(n, tol="TOL2_gmin"),
    "b8_scr_gshunt": lambda n: scr_deck(n, tol="TOL2_gshunt"),
    "b9_scr_maxstep01": lambda n: scr_deck(n, tol="TOL2_maxstep01"),
    "b10_scr_reltol1e5": lambda n: scr_deck(n, tol="TOL2_reltol1e5"),
    "b11_scr_vntol1e7": lambda n: scr_deck(n, tol="TOL2_vntol1e7"),
    "b12_scr_abstol1e12": lambda n: scr_deck(n, tol="TOL2_abstol1e12"),
    "b13_follower_step1n": lambda n: follower_deck(n, ramp_ns=1.0),
    "bx_scr_x4": lambda n: scr_deck(n, cycles=4),
    "bx_scr_x8": lambda n: scr_deck(n, cycles=8),
    # Stage C on stagger (preferred) — renamed if another variant chosen
    "c1_stagger_default": lambda n: scr_deck(n, tol="default", vin="stagger"),
    "c2_stagger_tol1": lambda n: scr_deck(n, tol="TOL1", vin="stagger"),
    "c3_stagger_gear_tol2": lambda n: scr_deck(n, tol="TOL2gear", vin="stagger"),
    "c4_stagger_vinj0": lambda n: scr_deck(n, vin="stagger", vinj_mv=0.0),
    "c5_stagger_vinjp05": lambda n: scr_deck(n, vin="stagger", vinj_mv=0.5),
    "c1_ramp50_default": lambda n: scr_deck(n, tol="default", vin="ramp50"),
    "c2_ramp50_tol1": lambda n: scr_deck(n, tol="TOL1", vin="ramp50"),
    "c3_ramp50_gear_tol2": lambda n: scr_deck(n, tol="TOL2gear", vin="ramp50"),
    "c4_ramp50_vinj0": lambda n: scr_deck(n, vin="ramp50", vinj_mv=0.0),
    "c5_ramp50_vinjp05": lambda n: scr_deck(n, vin="ramp50", vinj_mv=0.5),
    "c1_exact_default": lambda n: scr_deck(n, tol="default"),
    "c2_exact_tol1": lambda n: scr_deck(n, tol="TOL1"),
    "c3_exact_gear_tol2": lambda n: scr_deck(n, tol="TOL2gear"),
    "c4_exact_vinj0": lambda n: scr_deck(n, vinj_mv=0.0),
    "c5_exact_vinjp05": lambda n: scr_deck(n, vinj_mv=0.5),
    "bx8_stagger": lambda n: scr_deck(n, vin="stagger", cycles=8),
    "bx8_ramp50": lambda n: scr_deck(n, vin="ramp50", cycles=8),
    "bx8_stiff_pbfold": lambda n: scr_deck(n, cycles=8, extra="Vpbf pb_fold 0 0.73877566\n"),
    "bx8_cpb10p": lambda n: scr_deck(n, cycles=8, extra="Cpb pb_fold 0 10p\n"),
    "bx8_vh02": lambda n: scr_deck(n, cycles=8, vh=0.2),
    "bx8_clock20n": lambda n: scr_deck(n, cycles=8, clock_edge=20.0),
    "bx8_gmin1e10": lambda n: scr_deck(n, cycles=8, tol="TOL2_gmin"),
    "bx8_gshunt": lambda n: scr_deck(n, cycles=8, tol="TOL2_gshunt"),
    "bx8_maxstep01": lambda n: scr_deck(n, cycles=8, tol="TOL2_maxstep01"),
    "bx8_reltol1e5": lambda n: scr_deck(n, cycles=8, tol="TOL2_reltol1e5"),
    "bx8_vntol1e7": lambda n: scr_deck(n, cycles=8, tol="TOL2_vntol1e7"),
    "bx8_abstol1e12": lambda n: scr_deck(n, cycles=8, tol="TOL2_abstol1e12"),
    "cx4_stagger_tol2": lambda n: scr_deck(n, vin="stagger", cycles=4),
    "cx4_stagger_default": lambda n: scr_deck(n, vin="stagger", cycles=4, tol="default"),
    "cx4_stagger_tol1": lambda n: scr_deck(n, vin="stagger", cycles=4, tol="TOL1"),
    "cx4_stagger_gear_tol2": lambda n: scr_deck(n, vin="stagger", cycles=4, tol="TOL2gear"),
    "cx4_stagger_vinj0": lambda n: scr_deck(n, vin="stagger", cycles=4, vinj_mv=0.0),
    "cx4_stagger_vinjp05": lambda n: scr_deck(n, vin="stagger", cycles=4, vinj_mv=0.5),
}


def read_raw(path):
    names, vals, state = [], [], 0
    for line in open(path):
        if state == 0:
            if line.startswith("Variables:"):
                state = 1
        elif state == 1:
            m = re.match(r"\s*\d+\s+(\S+)", line)
            if m:
                names.append(m.group(1))
            if line.startswith("Values:"):
                state = 2
        else:
            vals.extend(line.split())
    n = len(names); pts = []
    for i in range(0, len(vals) - n, n + 1):
        try:
            pts.append([float(x) for x in vals[i + 1:i + 1 + n]])
        except ValueError:
            break
    return names, pts


def interp(pts, names, col, t_ns):
    j = names.index(col); ts = [p[0] * 1e9 for p in pts]
    i = bisect.bisect_left(ts, t_ns)
    if i == 0:
        return pts[0][j]
    if i >= len(pts):
        return pts[-1][j]
    t0, t1 = ts[i - 1], ts[i]
    if t1 == t0:
        return pts[i][j]
    f = (t_ns - t0) / (t1 - t0)
    return pts[i - 1][j] * (1 - f) + pts[i][j] * f


def extract(name, rc, log):
    out = {"rc": rc}
    m = re.search(r"Timestep too small; time = ([0-9.e+-]+), timestep = ([0-9.e+-]+): trouble with node \"([^\"]+)\"", log)
    if m:
        out["abort"] = {"time_s": float(m.group(1)), "timestep_s": float(m.group(2)),
                        "node": m.group(3)}
    out["gmin_stepping_in_log"] = "gmin stepping" in log
    raw = os.path.join(DECKS, name + ".raw")
    if not os.path.exists(raw):
        out["error"] = "no raw"
        return out
    names, pts = read_raw(raw)
    out["raw_columns"] = names; out["npts"] = len(pts)
    out["tmax_ns"] = pts[-1][0] * 1e9 if pts else None
    # garbage-point check: any |v(out)| > 5 V
    j = names.index("v(out)")
    out["out_absmax_v"] = max(abs(p[j]) for p in pts) if pts else None
    if rc != 0:
        return out
    if "follower" in name:
        step_end = 610.0 if "step10n" in name else 601.0
        for tag, dt in (("sample", 530), ("mid", 1500), ("long", 2500)):
            v = interp(pts, names, "v(out)", step_end + dt)
            out[f"out_{tag}_v"] = v
            out[f"err_{tag}_uv"] = (v - 1.85) * 1e6
        out["tail_uv"] = out["err_long_uv"] - out["err_mid_uv"]
        out["pre_out_v"] = interp(pts, names, "v(out)", 590)
    else:
        out["out_pre_v"] = interp(pts, names, "v(out)", 590)
        out["pb_fold_pre_v"] = interp(pts, names, "v(pb_fold)", 590)
        out["nb_cascn_pre_v"] = interp(pts, names, "v(nb_cascn)", 590)
        for tag, dt in (("sample", 530), ("mid", 1500), ("long", 2500)):
            v = interp(pts, names, "v(out)", PHI2_START + dt)
            out[f"out_{tag}_v"] = v
            out[f"e_{tag}_uv"] = (abs(v - out["out_pre_v"]) - 0.2) * 1e6
        out["tail_uv"] = out["e_long_uv"] - out["e_mid_uv"]
        out["D_uv"] = abs(out["e_sample_uv"] - out["e_long_uv"])
        # per-transition extraction for multi-cycle decks
        mc = re.search(r"_x(\d+)$", name)
        if mc:
            ncyc = int(mc.group(1)); trans = []
            for c in range(ncyc):
                phi1_t = 600 + c * 3286.0; phi2_t = phi1_t + 610.0
                pre = interp(pts, names, "v(out)", phi1_t - 10)
                row = {"cycle": c, "out_pre_v": pre}
                for tag, dt in (("sample", 530), ("mid", 1500), ("long", 2500)):
                    v = interp(pts, names, "v(out)", phi2_t + dt)
                    row[f"out_{tag}_v"] = v
                    row[f"e_{tag}_uv"] = (abs(v - pre) - 0.2) * 1e6
                row["tail_uv"] = row["e_long_uv"] - row["e_mid_uv"]
                row["D_uv"] = abs(row["e_sample_uv"] - row["e_long_uv"])
                trans.append(row)
            out["transitions"] = trans
        # pb_fold excursion during phi1 edge window
        jj = names.index("v(pb_fold)")
        win = [p[jj] for p in pts if 590 <= p[0] * 1e9 <= 1300]
        if win:
            out["pb_fold_minmax_phi1_v"] = [min(win), max(win)]
    return out


def load_json(p, default):
    return json.load(open(p)) if os.path.exists(p) else default


def main(argv):
    led = load_json(LEDGER, {"cap": CAP, "counts": {"total": 0}, "entries": [],
                             "counting_rule": "every ngspice invocation=1 vs cap24 pre-incremented incl failures/timeouts; no identical retry; unspent expires",
                             "authority": "autonomous mission workstream A routine; DESIGN.md pre-registered; PhaseB HOLD; no push"})
    res = load_json(RESULTS, {"decks": {}})
    for name in argv:
        if name not in DECKS_DEF:
            print(f"unknown deck {name}"); return 2
        if name in res["decks"]:
            print(f"STOP {name} already run (no identical retry)"); return 2
        if led["counts"]["total"] >= CAP:
            print("STOP cap24 reached"); return 2
        body = DECKS_DEF[name](name)
        path = os.path.join(DECKS, name + ".spice")
        open(path, "w").write(body)
        led["counts"]["total"] += 1
        entry = {"n": led["counts"]["total"], "name": name, "status": "running",
                 "deck_sha256": hashlib.sha256(body.encode()).hexdigest()}
        led["entries"].append(entry)
        json.dump(led, open(LEDGER, "w"), indent=1)
        print(f"[cap {led['counts']['total']}/{CAP}] {name}", flush=True)
        t0 = time.time()
        try:
            r = subprocess.run([NGSPICE, "-b", path], cwd=DECKS,
                               capture_output=True, text=True, timeout=300)
            log, rc = r.stdout + r.stderr, r.returncode
        except subprocess.TimeoutExpired as ex:
            log = ((ex.stdout or b"").decode(errors="replace")
                   if isinstance(ex.stdout, bytes) else (ex.stdout or "")) + "\nTIMEOUT\n"
            rc = "timeout"
        open(os.path.join(LOGS, name + ".log"), "w").write(log)
        entry.update(status="done", rc=rc, wall_s=round(time.time() - t0, 3))
        json.dump(led, open(LEDGER, "w"), indent=1)
        d = extract(name, rc, log)
        d.update(wall_s=entry["wall_s"], deck_sha256=entry["deck_sha256"])
        res["decks"][name] = d
        json.dump(res, open(RESULTS, "w"), indent=1)
        print(json.dumps({name: {k: v for k, v in d.items()
                                 if k not in ("raw_columns",)}}, indent=1), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))