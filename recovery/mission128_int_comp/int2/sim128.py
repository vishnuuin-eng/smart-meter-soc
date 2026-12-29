#!/usr/bin/env python3
"""Mission128b Int2 PEX sim: Magic caps lumped per labelled net to vss [E]
added to as-laid deck (mnc bulk=vss); vs schematic-original anchor
(ota_fc_v3 bulk=nd1/nd2) and as-laid schematic. TG w2/L0.5 switches
(Mission094 tg variant; rst also TG). Corners/cases as Mission094."""
import collections, json, pathlib, re, subprocess
import numpy as np
M = pathlib.Path(__file__).parent
ADC = M.parents[2] / "adc"
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
CORN = {"tt27": ("typical", 27, 3.3), "ss105": ("ss", 105, 3.0),
        "ffm40": ("ff", -40, 3.6)}
T = 1.220703125

caps = collections.defaultdict(float); ncap = 0
for ln in open(M / "magic_pex/int2_128_magic_pex.spice"):
    m = re.match(r"C\d+ (\S+) (\S+) ([\d.]+)f", ln)
    if not m: continue
    a, b, v = m.group(1), m.group(2), float(m.group(3)); ncap += 1
    for n in (a, b):
        if not n.startswith("a_"): caps[n] += v
MAP = {"NS2": "ns2", "NCD": "ncd", "NB2": "nb2", "N2": "n2", "OUT": "out",
       "ND1": "xota.nd1", "ND2": "xota.nd2", "NA": "xota.na",
       "NB": "xota.nb", "NO": "xota.no", "NT": "xota.nt"}
pex_lines = []
for n, v in sorted(caps.items()):
    if n not in MAP: continue
    pex_lines.append(f"Cpex_{n} {MAP[n]} 0 {v:.2f}f")
(M / "pex_caps128.json").write_text(json.dumps(
    dict(n_caps=ncap, per_net_fF={k: round(v, 1) for k, v in sorted(caps.items())},
         total_fF=round(sum(caps.values()), 1)), indent=1))
print("pex caps", ncap, {k: round(v, 1) for k, v in sorted(caps.items()) if v > 5})

ota_orig = (ADC / "ota_fc_v3.spice").read_text()
ota_aslaid = ota_orig.replace(".subckt ota_fc_v3", ".subckt ota_aslaid") \
    .replace("Xmnc1 na nb_cascn nd1 nd1", "Xmnc1 na nb_cascn nd1 vss") \
    .replace("Xmnc2 out nb_cascn nd2 nd2", "Xmnc2 out nb_cascn nd2 vss") \
    .replace(".ends ota_fc_v3", ".ends ota_aslaid")
assert "nd1 vss" in ota_aslaid and "nd2 vss" in ota_aslaid

def deck(name, corn, vx1, vdac, variant):
    lib, temp, vdd = CORN[corn]
    d = (f"{name}\n.include {PDK}/design.ngspice\n.param fnoicor=0\n"
         f".param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
         f".lib {PDK}/sm141064.ngspice {lib}\n"
         f".lib {PDK}/sm141064.ngspice res_{lib}\n"
         f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
         f".include {ADC}/bias_gen.spice\n")
    if variant == "orig":
        d += f".include {ADC}/ota_fc_v3.spice\n"
        ota = "ota_fc_v3"
    else:
        d += ota_aslaid + "\n"; ota = "ota_aslaid"
    d += (f"Vdd vdd 0 {vdd}\nVcm vcm 0 1.65\nVx1 vx1 0 {vx1}\nVdac vdac 0 {vdac}\n"
          "Ipb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
          "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n"
          f"Xota vcm n2 out vdd 0 pb_tail pb_fold nb_cascn {ota}\n"
          f"Vphi1 phi1 0 PULSE(0 {vdd} 0.05u 5n 5n 0.5u {T}u)\n"
          f"Vphi1b phi1b 0 PULSE({vdd} 0 0.05u 5n 5n 0.5u {T}u)\n"
          f"Vphi2 phi2 0 PULSE(0 {vdd} 0.65u 5n 5n 0.5u {T}u)\n"
          f"Vphi2b phi2b 0 PULSE({vdd} 0 0.65u 5n 5n 0.5u {T}u)\n"
          f"Vrst rst 0 PULSE(0 {vdd} 0 5n 5n 0.04u 20u)\n"
          f"Vrstb rstb 0 PULSE({vdd} 0 0 5n 5n 0.04u 20u)\n"
          "Cs2 ns2 nb2 0.25p\nCd2 ncd nb2 0.25p\nCf2 out n2 4p\nCl2 out 0 1.0p\n")
    sw = [("s1", "ns2", "vx1", "phi1"), ("s2", "ns2", "vcm", "phi2"),
          ("s3", "nb2", "vcm", "phi1"), ("s4", "nb2", "n2", "phi2"),
          ("s5", "ncd", "vdac", "phi1"), ("s6", "ncd", "vcm", "phi2"),
          ("srst", "out", "n2", "rst")]
    for s, a, b, ph in sw:
        d += (f"X{s}n {a} {ph} {b} 0 nfet_03v3 w=2u l=0.5u m=1 par=1\n"
              f"X{s}p {a} {ph}b {b} vdd pfet_03v3 w=2u l=0.5u m=1 par=1\n")
    if variant == "pex":
        d += "\n".join(pex_lines) + "\n"
    d += (".ic v(out)=1.65 v(n2)=1.65 v(ns2)=1.65 v(ncd)=1.65 v(nb2)=1.65\n"
          f".tran 1n {6*T:.4f}u\n.control\nrun\nset filetype=ascii\n"
          f"wrdata {M}/sim/{name}.csv v(out) v(n2) i(vdd)\n.endc\n.end\n")
    return d

def run_one(name, corn, vx1, vdac, variant):
    (M / f"sim/{name}.spice").write_text(deck(name, corn, vx1, vdac, variant))
    r = subprocess.run([NG, "-b", str(M / f"sim/{name}.spice")],
                       capture_output=True, text=True, timeout=900)
    (M / f"sim/{name}.log").write_text(r.stdout + r.stderr)
    rows = []
    for line in open(M / f"sim/{name}.csv"):
        q = line.split()
        if len(q) >= 6:
            try: rows.append([float(x) for x in q])
            except ValueError: pass
    t = np.array([r_[0] for r_ in rows]); vo = np.array([r_[1] for r_ in rows])
    idd = np.array([r_[5] for r_ in rows])
    at = lambda tus: float(np.interp(tus * 1e-6, t, vo))
    ends = [at(1.14 + k * T) for k in range(5)]
    steps = [(ends[k + 1] - ends[k]) * 1e3 for k in range(4)]
    dec = [at(0.65 + 0.425 + k * T) for k in range(5)]
    resid = [(dec[k] - ends[k]) * 1e3 for k in range(5)]
    expect = 0.0625 * ((vx1 - 1.65) + (vdac - 1.65)) * 1e3
    med = float(np.median(steps[1:]))
    res = dict(corner=corn, variant=variant, expect_step_mV=round(expect, 3),
               steps_mV=[round(s, 3) for s in steps],
               step_median_mV=round(med, 3),
               step_err_pct=round((med / expect - 1) * 100, 3) if expect else None,
               decision_resid_mV=[round(x, 4) for x in resid],
               idd_uA=round(float(-np.mean(idd[t > 2e-6])) * 1e6, 1))
    print(name, res)
    return res

results = {}
for corn in CORN:
    for case, vx1, vdac in [("typ", 2.05, 1.25), ("sum800", 2.05, 2.05),
                            ("sum-800", 1.25, 1.25)]:
        for variant in ("orig", "aslaid", "pex"):
            name = f"{variant}_{corn}_{case}"
            results[name] = run_one(name, corn, vx1, vdac, variant)
(M / "sim/results128.json").write_text(json.dumps(results, indent=1))
print("SIM128_DONE")
