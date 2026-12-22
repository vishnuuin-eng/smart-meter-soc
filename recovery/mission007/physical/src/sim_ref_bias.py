#!/usr/bin/env python3
"""MISSION007-B combined sim: gensplit cascode + pmirror_ratio + rset_snake.
Ideal servo (behavioral clamp, gain50) forces X=Vref across Rset;
servo opamp/bandgap themselves NOT simulated here (documented remains).
Bodies: schematic / cap-PEX / R-PEX extracted (all 3 cells)."""
import json, os, re, statistics, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(HERE, "results"); DECKS = os.path.join(HERE, "decks")
LOGS = os.path.join(HERE, "logs")
for d in (DECKS, LOGS): os.makedirs(d, exist_ok=True)
LIB = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice")
DES = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice")
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
CELLS = ["ws_cascode_gensplit", "pmirror_ratio", "rset_snake"]
# per-block node rename for branch-current senses
RENAME = {"ws_cascode_gensplit": {"TOP": "TOPC", "VB": "VBC"},
          "pmirror_ratio": {"TOP": "TOPP", "VB": "VBP", "X": "XP"},
          "rset_snake": {"X": "XR"}}
GLOBAL = {"TOPC", "VBC", "TOPP", "VBP", "XP", "XR", "OUT", "VSS", "VDD", "PG"}

def xnode(cell, n):
    if n == "VSUBS": return "VSS"  # substrate tie; floating VSUBS singular-matrix
    n = RENAME[cell].get(n, n)
    if n in GLOBAL: return n
    return f"{cell[:2]}_{n.replace('.', '_').replace('#', '')}"

def parse_body(cell, kind):
    """kind: schem|cap|rpex. Returns (lines, reps, stats)."""
    if kind == "schem":
        path = os.path.join(RES, f"schematic_{cell}.spice")
    else:
        path = os.path.join(RES, f"{cell}_{kind}_pex.spice" if kind=="cap" else f"{cell}_r_pex.spice")
    lines, reps, caps, ress = [], {}, [], []
    for raw in open(path):
        s = raw.strip()
        if not s or s.startswith("*") or s.startswith(".subckt") or s.startswith(".ends"):
            continue
        if s.startswith(".option scale"):
            continue  # converted to physical units below; scale breaks resistor terminal model (+1.5%) and MC area
        m = re.match(r"(X\S+) (\S+) (\S+) (\S+) (\S+) ((?:nfet|pfet)_03v3 .*)$", s)
        if m:
            name, a, b, c, d, rest = m.groups()
            if kind == "schem":
                dn, gn, sn, bn = a, b, c, d
            else:  # extracted order: source gate drain body
                sn, gn, dn, bn = a, b, c, d
            if kind != "schem":
                rest = re.sub(r"\bw=(\d+)", lambda m: f"w={int(m.group(1))*0.005:g}u", rest)
                rest = re.sub(r"\bl=(\d+)", lambda m: f"l={int(m.group(1))*0.005:g}u", rest)
            newname = f"X{cell[:2]}{name[1:]}"
            lines.append(f"{newname} {xnode(cell,dn)} {xnode(cell,gn)} "
                         f"{xnode(cell,sn)} {xnode(cell,bn)} {rest}")
            base = lambda n: n.split(".")[0]
            key = (base(dn), base(gn), base(sn))
            kindmap = {("MIDR", "TOP", "VSS"): "BR", ("TOP", "VB", "MIDR"): "CR",
                       ("VB", "VB", "VSS"): "GEN", ("X", "PG", "VDD"): "REF",
                       ("TOP", "PG", "VDD"): "PTOP", ("VB", "PG", "VDD"): "PGEN"}
            if key in kindmap and kindmap[key] not in reps:
                reps[kindmap[key]] = newname.lower()
            continue
        m = re.match(r"(X\S+) (\S+) (\S+) (\S+) (ppolyf_u .*)$", s)
        if m:
            name, a, b, c, rest = m.groups()
            if kind != "schem":
                rest = re.sub(r"r_width=(\d+)", lambda m: f"r_width={int(m.group(1))*0.005:g}u", rest)
                rest = re.sub(r"r_length=(\d+)", lambda m: f"r_length={int(m.group(1))*0.005:g}u", rest)
            lines.append(f"X{cell[:2]}{name[1:]} {xnode(cell,a)} {xnode(cell,b)} "
                         f"{xnode(cell,c)} {rest}")
            reps.setdefault("RSET", f"x{cell[:2]}{name[1:]}".lower())
            continue
        if s.startswith("C"):
            f = s.replace(" **FLOATING", "").split()
            lines.append(f"C{cell[:2]}{f[0][1:]} {xnode(cell,f[1])} {xnode(cell,f[2])} {f[3]}")
            caps.append(f[3]); continue
        if s.startswith("R"):
            f = s.split()
            lines.append(f"R{cell[:2]}{f[0][1:]} {xnode(cell,f[1])} {xnode(cell,f[2])} {f[3]}")
            ress.append(float(f[3])); continue
        raise ValueError(f"unparsed {cell} {kind}: {s}")
    def cap_fF(v):
        mult={"f":1,"p":1e3,"n":1e6,"u":1e9}
        return float(v[:-1])*mult[v[-1]] if v[-1] in mult else float(v)*1e15
    stats = dict(n_caps=len(caps), cap_total_fF=round(sum(cap_fF(c) for c in caps), 2),
                 n_res=len(ress), r_total_ohm=round(sum(ress), 1),
                 r_max_ohm=round(max(ress), 1) if ress else 0)
    return lines, reps, stats

def body(kind, rscale_len=None):
    lines, reps, stats = [], {}, {}
    for cell in CELLS:
        l, r, st = parse_body(cell, kind)
        if rscale_len and cell == "rset_snake":
            l = [re.sub(r"r_length=[\d.]+u", f"r_length={rscale_len}u", x) for x in l]
        lines += l; reps.update(r); stats[cell] = st
    return "\n".join(lines), reps, stats

def deck(name, kind, corner="typical", rescorner="res_typical", temp=27, vdd=3.3,
         vref=1.2162, mismatch=False, tran_ramp_us=None, rlen=None, dc_sweep=True):
    b, reps, stats = body(kind, rlen)
    ramp = ""
    if tran_ramp_us:
        vsrc = f"Vdd vdd 0 PULSE(0 {vdd} 0 {tran_ramp_us}u {tran_ramp_us}u 200u 400u)"
    else:
        vsrc = f"Vdd vdd 0 {vdd}"
    ctrl = ["op",
            "echo OP_X $&v(XR)", "echo OP_PG $&v(PG)",
            "echo OP_TOP $&v(TOPC)", "echo OP_VB $&v(VBC)",
            "echo OP_MIDR $&v(ws_MIDR)" if kind == "schem" else "echo OP_MIDR 0",
            "echo OP_IOUT $&i(Vout)", "echo OP_ITOP $&i(VsenseTOP)",
            "echo OP_IVB $&i(VsenseVB)", "echo OP_IX $&i(VsenseX)",
            "echo OP_IDD $&i(Vdd)"]
    for k in ("BR", "CR", "GEN", "REF"):
        if k in reps:
            ctrl.append(f"echo OP_VTH_{k} $&@m.{reps[k]}.m0[vth]")
    if tran_ramp_us:
        step = 0.2 if tran_ramp_us <= 10 else 2.0; stop = 40 if tran_ramp_us <= 10 else 250
        ctrl += [f"tran {step}u {stop}u", f"wrdata {name}_tran.txt v(XR) v(PG) v(VBC) i(Vout) i(Vdd)"]
    elif dc_sweep:
        ctrl += ["dc Vout 0.3 2.5 0.05", f"wrdata {name}_dc.txt i(Vout)"]
    return (f"""* {name}
.include {DES}
.options numdgt=10 abstol=1e-12 gmin=1e-11 itl1=500
.nodeset v(PG)=1.93 v(XR)=1.2162 v(TOPC)=0.89 v(VBC)=1.21
{'.param sw_stat_mismatch=1' if mismatch else ''}
.lib {LIB} {corner}
.lib {LIB} {rescorner}
.options temp={temp}
{vsrc}
Vss VSS 0 0
Vout OUT 0 1.65
VsenseTOP TOPP TOPC 0
VsenseVB VBP VBC 0
VsenseX XP XR 0
Bpg PG 0 V={{1.93+0.6*tanh(50*(v(XR)-{vref})/0.6)}}
Cpg PG 0 1p
{b}
.control
{chr(10).join(ctrl)}
.endc
.end
""", reps, stats)

def run(name, **kw):
    txt, reps, stats = deck(name, **kw)
    p = os.path.join(DECKS, name + ".spice"); open(p, "w").write(txt)
    r = subprocess.run([NG, "-b", p], cwd=DECKS, capture_output=True, text=True, timeout=120)
    open(os.path.join(LOGS, name + ".log"), "w").write(r.stdout + r.stderr)
    g = lambda pat: (float(re.search(pat + r"\s*=?\s*([-\d.eE+]+)", r.stdout).group(1))
                     if re.search(pat + r"\s*=?\s*([-\d.eE+]+)", r.stdout) else None)
    out = dict(name=name, kind=kw.get("kind", "schem"))
    for k in ("X", "PG", "TOP", "VB", "MIDR"):
        out[k.lower() + "_V"] = g("OP_" + k)
    for k in ("IOUT", "ITOP", "IVB", "IX", "IDD"):
        v = g("OP_" + k); out[k.lower() + "_uA"] = round(abs(v) * 1e6, 3) if v is not None else None
    if out["iout_uA"]:
        out["err_pct"] = round((out["iout_uA"] / 400 - 1) * 100, 4)
    if out["itop_uA"] and out["ivb_uA"]:
        out["igen_ratio"] = round(out["ivb_uA"] / out["itop_uA"], 4)
    for k in ("BR", "CR", "GEN", "REF"):
        out["vth_" + k.lower() + "_V"] = g("OP_VTH_" + k)
    if out.get("vth_br_V") and out.get("top_V"):
        out["vov_bottom_mV"] = round((out["top_V"] - out["vth_br_V"]) * 1e3, 1)
    if out.get("vth_cr_V") and out.get("vb_V"):
        out["vov_cascode_mV"] = round((out["vb_V"] - (out.get("midr_V") or 0) - out["vth_cr_V"]) * 1e3, 1) if out.get("midr_V") else None
    # dc sweep metrics
    dcf = os.path.join(DECKS, name + "_dc.txt")
    if os.path.exists(dcf) and kw.get("dc_sweep", True) and not kw.get("tran_ramp_us"):
        pts = {}
        for ln in open(dcf):
            f = ln.split()
            if len(f) >= 2: pts[round(float(f[0]), 4)] = abs(float(f[1]))
        if 1.4 in pts and 1.9 in pts and pts[1.9] != pts[1.4]:
            out["rout_secant_kohm"] = round(0.5 / (pts[1.9] - pts[1.4]) / 1e3, 1)
        # compliance: lowest Vout with local Rout>=500k (segment to next pt)
        comp = None
        vs = sorted(pts)
        for i in range(len(vs) - 1):
            di = pts[vs[i + 1]] - pts[vs[i]]
            if di > 0 and 0.05 / di >= 500e3:
                comp = vs[i]; break
        out["comp_rout500_V"] = comp
        i165 = pts.get(1.65)
        if i165:
            out["comp98_V"] = next((v for v in vs if pts[v] >= 0.98 * i165), None)
            out["iout_2p5_err_pct"] = round((pts.get(2.5, 0) / 400e-6 - 1) * 100, 3)
    out["_stats"] = stats
    return out

if __name__ == "__main__":
    results = {}
    # nominal three bodies
    for kind in ("schem", "cap", "rpex"):
        r = run(f"nom_{kind}", kind=kind)
        results[f"nom_{kind}"] = r; print(kind, {k: r[k] for k in r if k != "_stats"})
    # PVT schematic, resistor trimmed at tt (res_typical) + supply
    pvt = []
    for corner in ("typical", "ss", "ff"):
        for temp in (-40, 27, 125):
            r = run(f"pvt_{corner}_{temp}", kind="schem", corner=corner, temp=temp)
            pvt.append(r); print("pvt", corner, temp, r["err_pct"], r.get("rout_secant_kohm"),
                                  r["igen_ratio"], r.get("vov_bottom_mV"))
    for vdd in (3.0, 3.6):
        r = run(f"supply_{vdd}", kind="schem", vdd=vdd)
        pvt.append(r); print("supply", vdd, r["err_pct"], r.get("rout_secant_kohm"))
    results["pvt_trimmed_res"] = pvt
    # untrimmed resistor corners (absolute error demonstration)
    untrim = []
    for corner, rc in (("ss", "res_ss"), ("ff", "res_ff")):
        r = run(f"untrim_{corner}", kind="schem", corner=corner, rescorner=rc, dc_sweep=False)
        untrim.append(r); print("untrim", corner, r["err_pct"], r["ix_uA"])
    results["untrimmed_res_corner"] = untrim
    # Vref tolerance +-1%
    results["vref_tol"] = [run(f"vref_{s}", kind="schem", vref=1.2162 * f, dc_sweep=False)
                           for s, f in (("m1pct", 0.99), ("p1pct", 1.01))]
    # Rset trim range: length +-20% schematic (what trim must absorb)
    results["rset_len_sweep"] = [run(f"rlen_{int(f*100)}", kind="schem",
                                     rlen=round(137 * f, 2), dc_sweep=False)
                                 for f in (0.8, 1.2)]
    # startup tran ramps
    starts = []
    for ramp in (1, 10, 100):
        r = run(f"start_ramp{ramp}u", kind="schem", tran_ramp_us=ramp)
        tf = os.path.join(DECKS, f"start_ramp{ramp}u_tran.txt")
        rows = [list(map(float, ln.split())) for ln in open(tf)]
        # wrdata: t v(XR) t v(PG) t v(VBC) t i(Vout) t i(Vdd) -> cols 0,1,3,5,7,9
        final_i = abs(rows[-1][7])
        settle = next((row[0] * 1e6 for row in rows
                       if row[0] * 1e6 > ramp and abs(abs(row[7]) - final_i) < 0.01 * final_i), None)
        r["tran_final_iout_uA"] = round(final_i * 1e6, 2)
        r["tran_settle_1pct_us"] = settle
        r["tran_max_vb_V"] = round(max(row[5] for row in rows), 4)
        r["tran_max_idd_mA"] = round(max(abs(row[9]) for row in rows) * 1e3, 3)
        starts.append(r); print("start", ramp, r["tran_final_iout_uA"], settle, r["tran_max_vb_V"])
    results["startup_ideal_servo"] = starts
    # mismatch MC schematic n=30 (MOS only; resistor MC params are zero placeholders)
    mc = []
    for i in range(30):
        r = run(f"mc_{i:02d}", kind="schem", mismatch=True, dc_sweep=False)
        mc.append(r["iout_uA"])
    results["mc_schem_n30"] = dict(n=30, mean_uA=round(statistics.mean(mc), 3),
                                   sigma_pct=round(statistics.stdev(mc) / statistics.mean(mc) * 100, 4),
                                   min_uA=min(mc), max_uA=max(mc), samples_uA=mc)
    print("mc", results["mc_schem_n30"])
    json.dump(results, open(os.path.join(HERE, "sim_results.json"), "w"), indent=1)
    print("SIM_DONE")
