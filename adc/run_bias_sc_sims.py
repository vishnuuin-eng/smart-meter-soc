#!/usr/bin/env python3
"""Verify ota_fc_v2 + bias_gen (op/AC/follower, tt/ss/ff) and the SC
integrator TB (tb_sc_int.spice) with ngspice on GF180MCU.

Run from this directory:  python3 run_bias_sc_sims.py
Prints a summary table; raw ascii files are written next to the decks.
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
IBIAS = "12u"


def parse_ascii_raw(path, nvars):
    """Parse ngspice ascii raw: returns list of rows (lists of floats).
    Complex values appear as 're,im' tokens."""
    toks = []
    with open(path) as f:
        txt = f.read()
    # variable count (including the sweep variable) from the header --
    # trusting a caller-supplied count silently misaligns every row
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
    # token stream: idx, then nvars values (complex counts as 2)
    # detect complex by re-reading header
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
                       capture_output=True, text=True, timeout=600)
    log = r.stdout + r.stderr
    if "Error" in log and "raw" not in name:
        print(log[-2000:])
    return log


def header(corner, title):
    return (f"{title} {corner}\n"
            f".include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n"
            ".include bias_gen.spice\n"
            ".include ota_fc_v2.spice\n"
            "Vdd vdd 0 3.3\n"
            f"Ipb pb_tail 0 {IBIAS}\n"
            f"Inb 0 pb_fold {IBIAS}\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n"
            "Vtie pb_tail pb_out 0\n")


def op_check(corner):
    body = header(corner, "OTA v2 + bias_gen op") + """
Vi1 inp 0 1.65
Vi2 inn 0 1.65
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn pb_cascp pb_out ota_fc_v2
Cl out 0 1p
.op
.control
run
print v(pb_tail) v(pb_fold) v(nb_cascn) v(pb_cascp) v(out)
print v(xota.nt) v(xota.nd1) v(xota.nd2) v(xota.na) v(xota.nb) v(xota.no)
print i(vdd)
.endc
.end
"""
    log = run_deck(f"tb_v2_op_{corner}.spice", body)
    vals = {}
    for line in log.splitlines():
        line = line.strip()
        for key in ["v(pb_tail)", "v(pb_fold)", "v(nb_cascn)", "v(pb_cascp)",
                    "v(out)", "v(xota.nt)", "v(xota.nd1)", "v(xota.nd2)",
                    "v(xota.na)", "v(xota.nb)", "v(xota.no)", "i(vdd)"]:
            if line.startswith(key + " ="):
                try:
                    vals[key] = float(line.split("=")[1])
                except ValueError:
                    pass
    return vals


def ac_check(corner):
    # True differential gain via L-servo: inductor out->inn holds the
    # correct DC operating point (follower bias) but is AC-open above
    # ~10kHz, so the diff-drive (inp +0.5 / inn -0.5 via coupling cap)
    # measures open-loop A(s). A0 = plateau max in 1k-100kHz; GBW =
    # |A|=1 crossing above the plateau. (The naive follower method
    # A=T/(1-T) under-reads badly here: single-ended CM feedthrough
    # makes T deviate even with huge A_d -- verified on v1 OTA.)
    body = header(corner, "OTA v2 L-servo diff AC") + """
Va inp 0 DC 1.65 AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn 10n
Lservo out inn 100
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn pb_cascp pb_out ota_fc_v2
Cl out 0 1p
.ac dec 20 1k 10g
.control
run
set filetype=ascii
write ota_v2_ac_%s.raw v(out)
.endc
.end
""" % corner
    run_deck(f"tb_v2_ac_{corner}.spice", body)
    rows = parse_ascii_raw(os.path.join(HERE, f"ota_v2_ac_{corner}.raw"), 2)
    # A0 estimate: |v(out)| at 10kHz (servo released, before the
    # dominant pole; the band max near 16kHz is L-servo peaking x6).
    r10 = min(rows, key=lambda r: abs(math.log10(r[0] / 1e4)))
    gain0 = abs(r10[1])
    gbw = pm = None
    for a, b in zip(rows, rows[1:]):
        if a[0] < 1e5:
            continue
        ga, gb = abs(a[1]), abs(b[1])
        if ga >= 1.0 > gb:
            t = math.log10(ga) / (math.log10(ga) - math.log10(gb))
            gbw = 10 ** (math.log10(a[0]) + t * (math.log10(b[0]) - math.log10(a[0])))
            pm = 180 + math.degrees(math.atan2(a[1].imag, a[1].real))
            break
    return 20 * math.log10(gain0), gbw, pm


def follower_check(corner):
    body = header(corner, "OTA v2 follower") + """
Va inp 0 DC 1.65 PULSE(1.65 1.75 0.2u 1n 1n 5u 10u)
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn pb_cascp pb_out ota_fc_v2
Cl out 0 1p
.tran 0.5n 2u
.control
run
set filetype=ascii
write ota_v2_follow_%s.raw v(out) v(inp)
.endc
.end
""" % corner
    run_deck(f"tb_v2_follow_{corner}.spice", body)
    rows = parse_ascii_raw(os.path.join(HERE, f"ota_v2_follow_{corner}.raw"), 3)
    t0 = 0.2e-6
    final = sum(r[1] for r in rows[-20:]) / 20
    step = final - 1.65
    res = {}
    for frac, name in [(0.01, "1%"), (0.001, "0.1%"), (0.0001, "100ppm")]:
        tt = None
        for r in rows:
            if r[0] > t0 and abs(r[1] - final) <= frac * abs(step):
                tt = (r[0] - t0) * 1e9
                break
        res[name] = tt
    return res


def integrator_check(corner):
    with open(os.path.join(HERE, "tb_sc_int.spice")) as f:
        body = f.read()
    body = body.replace("sm141064.ngspice typical",
                        f"sm141064.ngspice {corner}")
    body = body.replace("tb_sc_int_tt.raw", f"tb_sc_int_{corner}.raw")
    run_deck(f"tb_sc_int_{corner}.spice", body)
    rows = parse_ascii_raw(os.path.join(HERE, f"tb_sc_int_{corner}.raw"), 7)
    T = 1.220703125e-6
    # sample output at end of each phi2 (start+1.15us) and just before
    # next phi1 (settled value proxy: start+1.20us, phi2 already off but
    # Cf still connected to OTA in hold via floating top plate... use
    # the last phi2-high sample instead)
    def val_at(t, col=1):
        best = None
        for r in rows:
            if r[0] <= t:
                best = r[col]
            else:
                break
        return best
    out_cycles = []
    for k in range(10):
        t_end = k * T + 1.14e-6          # just before phi2 falls
        t_set = (k + 1) * T + 0.04e-6    # settled, before next phi1
        out_cycles.append((val_at(t_end), val_at(t_set)))
    return out_cycles


def main():
    corners = sys.argv[1:] or ["typical", "ss", "ff"]
    for c in corners:
        op = op_check(c)
        g, gbw, pm = ac_check(c)
        fol = follower_check(c)
        print(f"[{c}] op: pb_tail={op.get('v(pb_tail)', float('nan')):.3f} "
              f"pb_fold={op.get('v(pb_fold)', float('nan')):.3f} "
              f"nb_cascn={op.get('v(nb_cascn)', float('nan')):.3f} "
              f"pb_cascp={op.get('v(pb_cascp)', float('nan')):.3f} "
              f"vout={op.get('v(out)', float('nan')):.3f} "
              f"Idd={-op.get('i(vdd)', float('nan')) * 1e6:.1f}uA")
        print(f"[{c}] AC: gain={g:.1f}dB GBW={gbw / 1e6 if gbw else float('nan'):.1f}MHz "
              f"PM={pm if pm is None else round(pm, 1)}deg | "
              f"follower settle: " +
              " ".join(f"{k}={v:.0f}ns" if v else f"{k}=FAIL" for k, v in fol.items()))
    for c in corners:
        oc = integrator_check(c)  # (phi2-end, settled) per cycle
        settled = [s for _, s in oc]
        deltas = [round((b - a) * 1e3, 2) for a, b in zip(settled, settled[1:])
                  if a is not None and b is not None]
        resid = []
        for k, (e, s) in enumerate(oc):
            if e is not None and s is not None and k >= 3:
                resid.append(f"{(e - s) / 0.1 * 100:.3f}%")
        print(f"[{c}] SC integrator settled Vout per cycle: " +
              " ".join(f"{v:.4f}" if v is not None else "None" for v in settled))
        print(f"[{c}] SC integrator deltas (mV): {deltas}  (ideal +100.00 after Vin step)")
        print(f"[{c}] SC integrator phi2-end settling residual (% of 100mV step): {resid}")


if __name__ == "__main__":
    main()
