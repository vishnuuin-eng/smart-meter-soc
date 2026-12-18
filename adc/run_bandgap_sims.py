#!/usr/bin/env python3
"""Verify bandgap.spice (current-mode PNP bandgap + bias distribution)
on GF180MCU: PVT operating points (tt/ss/ff x -40/25/85/125C), line
sensitivity (VDD 3.0/3.3/3.6V), transient power-up via the startup
circuit, and integration with bias_gen + ota_fc_v2 (bandgap currents
replace the ideal 12uA sources of run_bias_sc_sims.py).

Run from this directory:  python3 run_bandgap_sims.py
Prints summary tables; generated tb_bg_* decks and raws stay beside
the script. Operating points are taken from transient power-up
(VDD ramp through the real startup circuit, sampled after settle):
plain .op converges to the degenerate zero-current solution, which
is exactly why the startup circuit exists.
"""
import math
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
MOS = {"tt": "typical", "ss": "ss", "ff": "ff"}
BJT = {"tt": "bjt_typical", "ss": "bjt_ss", "ff": "bjt_ff"}
RES = {"tt": "res_typical", "ss": "res_ss", "ff": "res_ff"}


def parse_ascii_raw(path, nvars):
    toks = []
    with open(path) as f:
        txt = f.read()
    for line in txt.splitlines():
        if line.startswith("No. Variables:"):
            nvars = int(line.split(":")[1])
            break
    i = txt.index("Values:")
    for t in txt[i + 7:].split():
        for part in t.split(","):
            try:
                toks.append(float(part))
            except ValueError:
                pass
    is_complex = "complex" in txt.split("Values:")[0].split("Flags:")[-1]
    per = 1 + nvars * (2 if is_complex else 1)
    rows = []
    for k in range(0, len(toks) - per + 1, per):
        vals = toks[k + 1:k + per]
        if is_complex:
            row = [vals[0]] + [complex(vals[2 * j], vals[2 * j + 1])
                               for j in range(1, len(vals) // 2)]
        else:
            row = vals
        rows.append(row)
    return rows


def run_deck(name, body):
    path = os.path.join(HERE, name)
    with open(path, "w") as f:
        f.write(body)
    r = subprocess.run(["ngspice", "-b", name], cwd=HERE,
                       capture_output=True, text=True, timeout=900)
    return r.stdout + r.stderr


def header(corner, title, temp=25, vdd=3.3):
    return (f"{title} {corner} temp={temp} vdd={vdd}\n"
            f".include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {BJT[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {RES[corner]}\n"
            f".options temp={temp}\n"
            ".include bias_gen.spice\n"
            ".include bias_gen_lp.spice\n"
            ".include ota_fc_v2.spice\n"
            ".include ota_fc_v3.spice\n"
            ".include bandgap.spice\n"
            f"Vdd vdd 0 PULSE(0 {vdd} 1u 20u 20u 3m 6m)\n"
            "Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap\n"
            "* diode loads mimicking the real bias nodes:\n"
            "* ibp/icp1 are NMOS sinks -> PMOS diode loads to vdd\n"
            "* ibn/icn2 are PMOS sources -> NMOS diode loads to vss\n"
            "Vsibp ibp ibpx 0\n"
            "Vsicp icp1 icp1x 0\n"
            "Vsibn ibnx ibn 0\n"
            "Vsicn icn2x icn2 0\n"
            "Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1\n"
            "Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1\n"
            "Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1\n"
            "Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1\n"
            "Rref vref 0 10meg\n")


VARS = ["v(vref)", "v(xbg.nt1)", "v(xbg.nt2)", "v(xbg.e2)", "v(xbg.e3)",
        "v(ibp)", "v(ibn)", "v(icp1)", "v(icn2)", "v(vdd)", "i(vdd)",
        "v(xbg.pg)", "i(vsibp)", "i(vsibn)", "i(vsicp)", "i(vsicn)"]


def tran_op(corner, temp=25, vdd=3.3, tstop="1.2m"):
    name = f"tb_bg_{corner}_{temp}_{vdd}.spice"
    raw = f"bg_{corner}_{temp}_{vdd}.raw"
    body = header(corner, "bandgap powerup", temp, vdd) + f"""
.tran 2u {tstop}
.control
run
set filetype=ascii
write {raw} {' '.join(VARS)}
.endc
.end
"""
    log = run_deck(name, body)
    if "Error" in log:
        print(log[-1500:])
    rows = parse_ascii_raw(os.path.join(HERE, raw), 1 + len(VARS))
    last = rows[-1]
    v = {VARS[i]: last[i + 1] for i in range(len(VARS))}
    v["dVbe_mV"] = abs(v["v(xbg.nt1)"] - v["v(xbg.e2)"]) * 1000
    v["rows"] = rows
    return v


def integration_check(corner):
    body = (f"bandgap+bias_gen+ota_fc_v2 integration {corner}\n"
            f".include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {BJT[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {RES[corner]}\n"
            ".include bias_gen.spice\n"
            ".include bias_gen_lp.spice\n"
            ".include ota_fc_v2.spice\n"
            ".include ota_fc_v3.spice\n"
            ".include bandgap.spice\n"
            "Vdd vdd 0 PULSE(0 3.3 1u 20u 20u 3m 6m)\n"
            "Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap\n"
            "Xbggen vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n"
            "Vibp ibp pb_tail 0\n"
            "Vibn ibn pb_fold 0\n"
            "Vi1 inp 0 1.65\n"
            "Vi2 inn 0 1.65\n"
            "Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn pb_cascp pb_out ota_fc_v2\n"
            "Cl out 0 1p\n"
            ".tran 2u 1.2m\n"
            ".control\n"
            "run\n"
            "set filetype=ascii\n"
            f"write bg_int_{corner}.raw v(vref) v(pb_tail) v(pb_fold) v(nb_cascn) v(pb_cascp) v(out) i(vdd)\n"
            ".endc\n"
            ".end\n")
    log = run_deck(f"tb_bg_int_{corner}.spice", body)
    if "Error" in log:
        print(log[-1500:])
    rows = parse_ascii_raw(os.path.join(HERE, f"bg_int_{corner}.raw"), 8)
    last = rows[-1]
    keys = ["v(vref)", "v(pb_tail)", "v(pb_fold)", "v(nb_cascn)",
            "v(pb_cascp)", "v(out)", "i(vdd)"]
    return {keys[i]: last[i + 1] for i in range(len(keys))}


def scint_check(corner):
    # Functional proof in the real application config: SC integrator
    # (tb_sc_int.spice structure, Cs/Cf=0.5) with bias_gen fed by the
    # bandgap instead of ideal 12uA sources. Vin step delayed to
    # 102.5us (after bandgap power-up) with a test-only Cf reset at
    # 100us. Reports per-cycle output steps after the Vin step
    # (ideal 100mV; step-10 ideal-bias result was +97.1mV tt).
    with open(os.path.join(HERE, "tb_sc_int.spice")) as f:
        src = f.read()
    lines = [ln for ln in src.splitlines()
             if not (ln.startswith(".lib") and "sm141064" in ln)
             and not (ln.startswith(".include") and "design.ngspice" in ln)]
    b = "\n".join(lines)
    hdr = (f".include {PDK}/design.ngspice\n"
           f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n"
           f".lib {PDK}/sm141064.ngspice {BJT[corner]}\n"
           f".lib {PDK}/sm141064.ngspice {RES[corner]}\n")
    b = b.replace(".include ota_fc_v2.spice\n",
                  ".include ota_fc_v2.spice\n.include bias_gen_lp.spice\n"
                  ".include ota_fc_v3.spice\n.include bandgap.spice\n")
    b = b.replace("Vdd vdd 0 3.3\n",
                  "Vdd vdd 0 PULSE(0 3.3 1u 20u 20u 3m 6m)\n")
    b = b.replace("Ipb pb_tail 0 12u\nInb 0 pb_fold 12u\n",
                  "Xbgap vdd 0 vref ibp ibn icp1 icn2 bandgap\n"
                  "Vibp ibp pb_tail 0\nVibn ibn pb_fold 0\n")
    b = b.replace("PWL(0 1.65 2.5u 1.65 2.51u 1.85 20u 1.85)",
                  "PWL(0 1.65 102.5u 1.65 102.51u 1.85 115u 1.85)")
    b = b.replace("Vrst rst 0 PULSE(0 3.3 0 5n 5n 0.04u 20u)",
                  "Vrst rst 0 PULSE(0 3.3 100u 5n 5n 0.04u 20u)")
    import re
    b = re.sub(r"\.tran[^\n]*\n\.control\nrun\nset filetype=ascii\nwrite[^\n]*\n\.endc\n",
               f".tran 1n 112u\n.control\nrun\nset filetype=ascii\nwrite bg_scint_{corner}.raw v(out) v(n1)\n.endc\n", b)
    log = run_deck(f"tb_bg_scint_{corner}.spice", hdr + b)
    if "Error" in log:
        print(log[-1500:])
    rows = parse_ascii_raw(os.path.join(HERE, f"bg_scint_{corner}.raw"), 3)
    T = 1.220703125e-6
    def val_at(t):
        best = None
        for r in rows:
            if r[0] <= t:
                best = r[1]
            else:
                break
        return best
    steps = []
    prev = None
    k0 = int(103e-6 / T)
    for k in range(k0, k0 + 6):
        v = val_at(k * T + 1.15e-6)
        if prev is not None and v is not None:
            steps.append((v - prev) * 1000)
        prev = v
    return steps


def main():
    print("=== Bandgap PVT operating points (VDD=3.3V, via power-up tran) ===")
    print(f"{'corner':6} {'temp':>5} {'Vref':>8} {'pg':>6} {'n1':>6} {'n2':>6} "
          f"{'dVbe_mV':>8} {'ibpV':>6} {'ibnV':>6} {'icp1V':>6} {'icn2V':>6} {'Isup_uA':>8}")
    results = {}
    for corner in ["tt", "ss", "ff"]:
        for temp in [-40, 25, 85, 125]:
            v = tran_op(corner, temp)
            results[(corner, temp)] = v
            print(f"{corner:6} {temp:>5} {v['v(vref)']:8.4f} "
                  f"{v['v(xbg.nt1)']:6.3f} {v['v(xbg.nt2)']:6.3f} "
                  f"{v['v(xbg.e2)']:6.3f} {v['dVbe_mV']:8.1f} "
                  f"{v['v(ibp)']:6.3f} {v['v(ibn)']:6.3f} "
                  f"{v['v(icp1)']:6.3f} {v['v(icn2)']:6.3f} "
                  f"{-v['i(vdd)'] * 1e6:8.1f} pg={v['v(xbg.pg)']:.3f} "
                  f"ibp={v['i(vsibp)']*1e6:.2f}u ibn={v['i(vsibn)']*1e6:.2f}u "
                  f"icp1={v['i(vsicp)']*1e6:.2f}u icn2={v['i(vsicn)']*1e6:.2f}u",
                  flush=True)
    print("\n=== Tempco vs 25C ===")
    for corner in ["tt", "ss", "ff"]:
        v25 = results[(corner, 25)]["v(vref)"]
        for temp in [-40, 85, 125]:
            vt = results[(corner, temp)]["v(vref)"]
            print(f"{corner} {temp}C: Vref={vt:.4f}  delta={(vt-v25)*1000:+.2f}mV "
                  f"({(vt-v25)/v25/(temp-25)*1e6:+.0f} ppm/K endpoint)")
    print("\n=== Line sensitivity (tt, 25C) ===")
    for vdd in [3.0, 3.3, 3.6]:
        v = tran_op("tt", 25, vdd)
        print(f"VDD={vdd}: Vref={v['v(vref)']:.4f} Isup={-v['i(vdd)']*1e6:.1f}uA")

    print("\n=== Startup detail (tt, 25C) ===")
    rows = results[("tt", 25)]["rows"]
    def at(t, col):
        best = None
        for r in rows:
            if r[0] <= t:
                best = r[col]
            else:
                break
        return best
    # cols: 0=t 1=vref 2=nt1 3=nt2 4=e2 5=e3 6=ibp 7=ibn 8=icp1 9=icn2 10=vdd 11=i(vdd)
    for t_us in [10, 30, 60, 100, 200, 400, 800, 1190]:
        t = t_us * 1e-6
        print(f"t={t_us:5}us Vdd={at(t,10):.3f} Vref={at(t,1):.4f} nt1={at(t,2):.3f} Isup={-at(t,11)*1e6:.1f}uA")

    print("\n=== Integration: bandgap -> bias_gen -> ota_fc_v2 (25C) ===")
    for corner in ["tt", "ss", "ff"]:
        v = integration_check(corner)
        print(f"{corner}: Vref={v['v(vref)']:.4f} pb_tail={v['v(pb_tail)']:.3f} "
              f"pb_fold={v['v(pb_fold)']:.3f} nb_cascn={v['v(nb_cascn)']:.3f} "
              f"pb_cascp={v['v(pb_cascp)']:.3f} Vout={v['v(out)']:.3f} "
              f"Isup={-v['i(vdd)']*1e6:.1f}uA")
    print("\n=== Bandgap-fed SC integrator (per-cycle step, ideal 100mV) ===")
    for corner in ["tt", "ss", "ff"]:
        steps = scint_check(corner)
        print(f"{corner}: steps mV = {[f'{x:.1f}' for x in steps]}")


if __name__ == "__main__":
    main()
