#!/usr/bin/env python3
"""Verify ota_fc_v3 (offset fix, milestone 5m): follower DC offset
vs CM at tt/ss/ff, op bias points, L-servo AC gain/GBW/PM, follower
settling, and the SC integrator coefficient (tb_sc_int adapted to
v3). Compares against ota_fc_v2 follower offset measured the same
way. Run from this directory:  python3 run_ota_v3_sims.py
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
IBIAS = "12u"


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
                       capture_output=True, text=True, timeout=600)
    return r.stdout + r.stderr


def header(corner, title, ota="ota_fc_v3"):
    # v2 needs the pb_cascp tie; v3 does not take that port.
    tie = "Vtie pb_tail pb_out 0\n" if ota == "ota_fc_v2" else ""
    xbg = "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n"
    return (f"{title} {corner}\n"
            f".include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n"
            ".include bias_gen.spice\n"
            f".include {ota}.spice\n"
            "Vdd vdd 0 3.3\n"
            f"Ipb pb_tail 0 {IBIAS}\n"
            f"Inb 0 pb_fold {IBIAS}\n"
            + xbg + tie)


def parse_prints(log, keys):
    vals = {}
    for line in log.splitlines():
        s = line.strip()
        for key in keys:
            if s.startswith(key + " ="):
                try:
                    vals[key] = float(s.split("=")[1])
                except ValueError:
                    pass
    return vals


def follower_offset(corner, cm, ota="ota_fc_v3"):
    if ota == "ota_fc_v2":
        xota = ("Xota inp out out vdd 0 pb_tail pb_fold nb_cascn "
                "pb_cascp pb_out ota_fc_v2")
    else:
        xota = "Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3"
    body = header(corner, f"{ota} follower DC offset", ota) + f"""
Vin inp 0 {cm}
{xota}
Cl out 0 1p
.op
.control
run
print v(out) v(xota.nt) v(xota.nd1) v(xota.nd2) v(xota.na) v(xota.nb) v(xota.no)
print i(vdd)
.endc
.end
"""
    tag = f"{ota.split('_')[-1]}_off_{corner}_{cm}"
    log = run_deck(f"tb_{tag}.spice", body)
    vals = parse_prints(log, ["v(out)", "v(xota.nt)", "v(xota.nd1)",
                              "v(xota.nd2)", "v(xota.na)", "v(xota.nb)",
                              "v(xota.no)", "i(vdd)"])
    return vals


def ac_check(corner):
    body = header(corner, "OTA v3 L-servo diff AC") + """
Va inp 0 DC 1.65 AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn 10n
Lservo out inn 100
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3
Cl out 0 1p
.ac dec 20 1k 10g
.control
run
set filetype=ascii
write ota_v3_ac_%s.raw v(out)
.endc
.end
""" % corner
    run_deck(f"tb_v3_ac_{corner}.spice", body)
    rows = parse_ascii_raw(os.path.join(HERE, f"ota_v3_ac_{corner}.raw"), 2)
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


def follower_settle(corner):
    body = header(corner, "OTA v3 follower") + """
Va inp 0 DC 1.65 PULSE(1.65 1.75 0.2u 1n 1n 5u 10u)
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3
Cl out 0 1p
.tran 0.5n 2u
.control
run
set filetype=ascii
write ota_v3_follow_%s.raw v(out) v(inp)
.endc
.end
""" % corner
    run_deck(f"tb_v3_follow_{corner}.spice", body)
    rows = parse_ascii_raw(os.path.join(HERE, f"ota_v3_follow_{corner}.raw"), 3)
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
    return res, final


def integrator_check(corner):
    with open(os.path.join(HERE, "tb_sc_int.spice")) as f:
        body = f.read()
    body = body.replace(".include ota_fc_v2.spice", ".include ota_fc_v3.spice")
    body = body.replace(
        "Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn pb_cascp pb_out ota_fc_v2",
        "Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3")
    body = body.replace("sm141064.ngspice typical",
                        f"sm141064.ngspice {corner}")
    body = body.replace("tb_sc_int_tt.raw", f"tb_sc_int_v3_{corner}.raw")
    run_deck(f"tb_sc_int_v3_{corner}.spice", body)
    rows = parse_ascii_raw(os.path.join(HERE, f"tb_sc_int_v3_{corner}.raw"), 7)
    T = 1.220703125e-6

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
        t_end = k * T + 1.14e-6
        t_set = (k + 1) * T + 0.04e-6
        out_cycles.append((val_at(t_end), val_at(t_set)))
    return out_cycles


def main():
    corners = sys.argv[1:] or ["typical", "ss", "ff"]
    cms = [1.2, 1.5, 1.65, 1.8, 2.0]
    print("== Follower DC offset (vout - Vin, mV): v3 vs v2 ==")
    for c in corners:
        line3, line2 = [], []
        for cm in cms:
            v3 = follower_offset(c, cm, "ota_fc_v3")
            v2 = follower_offset(c, cm, "ota_fc_v2")
            line3.append(f"CM{cm}={(v3.get('v(out)', 0) - cm) * 1e3:+.2f}")
            line2.append(f"CM{cm}={(v2.get('v(out)', 0) - cm) * 1e3:+.2f}")
            if cm == 1.65:
                print(f"[{c}] v3 op @CM1.65: nd1={v3.get('v(xota.nd1)', float('nan')):.3f} "
                      f"nd2={v3.get('v(xota.nd2)', float('nan')):.3f} "
                      f"na={v3.get('v(xota.na)', float('nan')):.3f} "
                      f"nb={v3.get('v(xota.nb)', float('nan')):.3f} "
                      f"no={v3.get('v(xota.no)', float('nan')):.3f} "
                      f"nt={v3.get('v(xota.nt)', float('nan')):.3f} "
                      f"Idd={-v3.get('i(vdd)', 0) * 1e6:.1f}uA")
        print(f"[{c}] v3: " + "  ".join(line3))
        print(f"[{c}] v2: " + "  ".join(line2))
    for c in corners:
        g, gbw, pm = ac_check(c)
        fol, fin = follower_settle(c)
        print(f"[{c}] v3 AC: gain={g:.1f}dB GBW={gbw / 1e6 if gbw else float('nan'):.1f}MHz "
              f"PM={pm if pm is None else round(pm, 1)}deg | follower settle: " +
              " ".join(f"{k}={v:.0f}ns" if v else f"{k}=FAIL" for k, v in fol.items()) +
              f" | follower final={fin:.4f} (step from 1.65)")
    for c in corners:
        oc = integrator_check(c)
        settled = [s for _, s in oc]
        deltas = [round((b - a) * 1e3, 2) for a, b in zip(settled, settled[1:])
                  if a is not None and b is not None]
        resid = []
        for k, (e, s) in enumerate(oc):
            if e is not None and s is not None and k >= 3:
                resid.append(f"{(e - s) / 0.1 * 100:.3f}%")
        print(f"[{c}] v3 SC integrator settled Vout per cycle: " +
              " ".join(f"{v:.4f}" if v is not None else "None" for v in settled))
        print(f"[{c}] v3 SC integrator deltas (mV): {deltas}  (ideal +100.00 after Vin step; v2 was +97.1)")
        print(f"[{c}] v3 SC integrator phi2-end settling residual (% of 100mV step): {resid}")


if __name__ == "__main__":
    main()
