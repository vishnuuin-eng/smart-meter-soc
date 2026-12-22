#!/usr/bin/env python3
"""Post-layout ngspice (Wtot=60u correction): schematic vs Magic PEX at
IREF=100uA, V(IOUT)=1.65V (slice-B operating point). Reports IOUT + error,
Vgs=V(IREF), Vth/Vov from the ngspice device operating point
(@m.<dev>.m0[vth]; Vov=Vgs-Vth, cf. slice B W50: Vgs=0.8919, Vth=0.6692,
Vov=223mV), and Rout=dVout/dIout by central difference of a fine DC sweep
1.55..1.75V step 0.01V about 1.65V, cross-checked vs 1/(sum of B-unit gds).
Extracted device pin order is s g d b (Magic ext2spice); reorder to d g s b.
PEX caps retained; no extracted resistors (ext2spice cap-only PEX)."""
import json, os, re, subprocess
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(HERE, "results")
LIB = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice")
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
IREF, VOUT = 100e-6, 1.65

def deck(name, body, ref_dev, out_devs):
    shows = "\n".join(
        [f"echo OP_VTH $&@m.{ref_dev}.m0[vth]",
         f"echo OP_GM_REF $&@m.{ref_dev}.m0[gm]"] +
        [f"echo OP_GDS_{d} $&@m.{d}.m0[gds]" for d in out_devs])
    return f"""* {name} Wtot60 Iref100u Vout1.65
.include {os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice")}
.lib {LIB} typical
Iref vdd IREF 100u
Vdd vdd 0 3.3
Vout IOUT 0 {VOUT}
Vss VSS 0 0
{body}
.control
op
echo OP_VIREF $&v(IREF)
echo OP_IIOUT $&i(Vout)
{shows}
dc Vout 1.55 1.75 0.01
wrdata {name}_dc.txt v(IREF) i(Vout)
.endc
.end
"""

schem = "\n".join(
    [f"XA{i} IREF IREF VSS VSS nfet_03v3 w=10u l=2u m=1 par=1" for i in range(1, 7)] +
    [f"XB{i} IOUT IREF VSS VSS nfet_03v3 w=10u l=2u m=1 par=1" for i in range(1, 7)] +
    [f"XD{i} VSS VSS VSS VSS nfet_03v3 w=10u l=2u m=1 par=1" for i in range(1, 3)])
pex_lines, pex_ref, pex_out = [], None, []
for line in open(os.path.join(RES, "nmos_mirror_abba_pex.spice")):
    m = re.match(r"(X\S+) (\S+) (\S+) (\S+) (\S+) (nfet_03v3 .*)$", line.strip())
    if m:  # s g d b -> d g s b
        name, drain, gate = m.group(1), m.group(4), m.group(3)
        pex_lines.append(f"{name} {drain} {gate} {m.group(2)} {m.group(5)} {m.group(6)}")
        if drain == "IREF" and gate == "IREF" and pex_ref is None:
            pex_ref = name.lower()
        if drain == "IOUT":
            pex_out.append(name.lower())
    elif line.startswith("C") or "scale" in line:
        pex_lines.append(line.strip())
assert pex_ref and len(pex_out) == 6, (pex_ref, pex_out)

def grab(pat, txt):
    m = re.search(pat + r"\s*=?\s*([-\d.eE+]+)", txt)
    return float(m.group(1)) if m else None

out = {}
for name, body, ref, outs in [
        ("schem_sim", schem, "xa1", [f"xb{i}" for i in range(1, 7)]),
        ("pex_sim", "\n".join(pex_lines), pex_ref, pex_out)]:
    path = os.path.join(RES, name + ".spice")
    open(path, "w").write(deck(name, body, ref, outs))
    r = subprocess.run([NG, "-b", path], cwd=RES, capture_output=True,
                       text=True, timeout=300)
    open(os.path.join(RES, name + ".log"), "w").write(r.stdout + r.stderr)
    vgs = grab("OP_VIREF", r.stdout)
    iout = abs(grab("OP_IIOUT", r.stdout))
    vth = grab("OP_VTH", r.stdout)
    gds = [grab(f"OP_GDS_{d}", r.stdout) for d in outs]
    # Rout: central difference dV/dI about 1.65V from wrdata (cols: vout, viref, vout, ivout)
    pts = {}
    for ln in open(os.path.join(RES, name + "_dc.txt")):
        f = ln.split()
        if len(f) >= 4:
            pts[round(float(f[0]), 4)] = abs(float(f[3]))
    rout = (1.66 - 1.64) / (pts[1.66] - pts[1.64])
    out[name] = dict(
        conditions=dict(iref_uA=100, vout_V=VOUT, corner="typical/tt", temp_C=27),
        vgs_V=vgs, vth_V=vth, vov_mV=round((vgs - vth) * 1e3, 2),
        iout_uA=round(iout * 1e6, 4),
        iout_err_pct=round((iout / IREF - 1) * 100, 4),
        ratio_iout_iref=round(iout / IREF, 6),
        rout_deriv_ohm=round(rout, 1), rout_deriv_kohm=round(rout / 1e3, 2),
        rout_1_over_sum_gds_kohm=round(1 / sum(gds) / 1e3, 2),
        gm_ref_unit_uS=round(grab("OP_GM_REF", r.stdout) * 1e6, 2),
        dc_sweep_iout_uA={str(k): round(v * 1e6, 4) for k, v in sorted(pts.items())})
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(RES, "pex_sim.json"), "w"), indent=1)
