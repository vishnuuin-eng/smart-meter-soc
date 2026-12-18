#!/usr/bin/env python3
"""OTA large-step settling verification (milestone 5o, scheduled
step 16): the 2nd-order modulator (step 15) locks but enters a
large limit cycle traced to OTA settling on 300-500mV steps
(step-10 verified only 100mV steps). This harness measures:

  1. Follower large steps (+/-100/300/500mV from CM=1.65V, CL=1pF):
     overshoot, residual at +400ns (decision-time proxy), time to
     settle within 10mV / 1mV / 100ppm of final.
  2. SC integrator large steps (tb_sc_int network, Cs/Cf=0.5):
     Vin step to Vcm+{0.2,0.4,0.6,1.0}V -> output steps of
     100/200/300/500mV per cycle; per-cycle settled delta vs ideal,
     phi2-end residual (value at phi2 end vs settled value next
     phi1), and peak overshoot during phi2.

Variants (bias = Ibias into bias_gen, scaling ALL OTA currents;
CL = follower/integrator load cap):
  base : ota_fc_v3, Ibias=12u, CL=1p   (step-14/15 configuration)
  bias2: ota_fc_v3, Ibias=24u, CL=1p   (all currents x2)
  cl03 : ota_fc_v3, Ibias=12u, CL=0.3p (load sensitivity)
  bias2cl03: Ibias=24u, CL=0.3p
  v4   : ota_fc_v4, Ibias=12u, CL=1p   (if present)

Run: python3 run_ota_large_sims.py [tt|ss|ff ...] [variant ...]
Default: corner tt, all variants. Decks/raws stay beside script.
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
T = 1.220703125e-6

VARIANTS = {
    "base":      {"ota": "ota_fc_v3", "ibias": "12u", "cl": "1p"},
    "bias2":     {"ota": "ota_fc_v3", "ibias": "24u", "cl": "1p"},
    "cl03":      {"ota": "ota_fc_v3", "ibias": "12u", "cl": "0.3p"},
    "bias2cl03": {"ota": "ota_fc_v3", "ibias": "24u", "cl": "0.3p"},
    "v4":        {"ota": "ota_fc_v4", "ibias": "12u", "cl": "1p"},
    "v4cl03":    {"ota": "ota_fc_v4", "ibias": "12u", "cl": "0.3p"},
}


def parse_ascii_raw(path, nvars):
    toks = []
    with open(path) as f:
        txt = f.read()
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


def run_deck(name, body, timeout=900):
    path = os.path.join(HERE, name)
    with open(path, "w") as f:
        f.write(body)
    r = subprocess.run(["ngspice", "-b", name], cwd=HERE,
                       capture_output=True, text=True, timeout=timeout)
    return r.stdout + r.stderr


def header(corner, title, var):
    return (f"{title} {corner} {var}\n"
            f".include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n"
            ".include bias_gen.spice\n"
            f".include {var['ota']}.spice\n"
            "Vdd vdd 0 3.3\n"
            f"Ipb pb_tail 0 {var['ibias']}\n"
            f"Inb 0 pb_fold {var['ibias']}\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n")


def follower_step(corner, varname, var, step_mv):
    """Follower step from 1.65V by step_mv. Returns dict of metrics."""
    vfinal = 1.65 + step_mv / 1000.0
    body = header(corner, "large-step follower", var) + f"""
Va inp 0 DC 1.65 PULSE(1.65 {vfinal:.3f} 0.2u 1n 1n 5u 10u)
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn {var['ota']}
Cl out 0 {var['cl']}
.tran 0.5n 2u
.control
run
set filetype=ascii
write lgfol_{varname}_{corner}_{step_mv:+d}.raw v(out) v(inp) i(vdd)
print i(vdd)
.endc
.end
"""
    log = run_deck(f"tb_lgfol_{varname}_{corner}_{step_mv:+d}.spice", body)
    rows = parse_ascii_raw(
        os.path.join(HERE, f"lgfol_{varname}_{corner}_{step_mv:+d}.raw"), 4)
    t0 = 0.2e-6
    final = sum(r[1] for r in rows[-40:]) / 40
    step = final - 1.65
    # overshoot: max excursion beyond final in step direction
    if step > 0:
        peak = max(r[1] for r in rows if r[0] > t0)
        ovs = (peak - final) / step * 100
    else:
        peak = min(r[1] for r in rows if r[0] > t0)
        ovs = (final - peak) / abs(step) * 100
    def settle_ns(thresh_v):
        # last time error exceeds thresh (must stay inside afterwards)
        last = None
        for r in rows:
            if r[0] > t0 and abs(r[1] - final) > thresh_v:
                last = r[0]
        return None if last is None else (last - t0) * 1e9
    def resid_at(dt_ns):
        tgt = t0 + dt_ns * 1e-9
        best = None
        for r in rows:
            if r[0] <= tgt:
                best = r[1]
            else:
                break
        return None if best is None else (best - final) * 1000  # mV
    idd = None
    for line in log.splitlines():
        if line.strip().startswith("i(vdd) ="):
            try:
                idd = -float(line.split("=")[1]) * 1e6
            except ValueError:
                pass
    return {"step_mV": step_mv, "final": final, "ovs_pct": ovs,
            "t_10mV": settle_ns(0.010), "t_1mV": settle_ns(0.001),
            "t_100ppm": settle_ns(abs(step) * 1e-4),
            "resid400_mV": resid_at(400), "resid550_mV": resid_at(550),
            "idd_uA": idd}


def scint_step(corner, varname, var, vin_step_mv):
    """SC integrator (Cs=Cd=0.5p... here single Cs 0.5p/Cf 1p as
    tb_sc_int): Vin steps to 1.65+vin_step at 2.5us; ideal output
    step per cycle = 0.5*vin_step. Measures settled deltas for the
    5 cycles after the step, phi2-end residual vs next-phi1 settled
    value, and peak overshoot during phi2 (relative to settled)."""
    vfin = 1.65 + vin_step_mv / 1000.0
    ideal = 0.5 * vin_step_mv
    body = header(corner, "large-step SC integrator", var) + f"""
Vcm vcm 0 1.65
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn {var['ota']}
Vin vin 0 PWL(0 1.65 2.5u 1.65 2.51u {vfin:.3f} 20u {vfin:.3f})
Vphi1 phi1 0 PULSE(0 3.3 0.05u 5n 5n 0.5u 1.220703125u)
Vphi2 phi2 0 PULSE(0 3.3 0.65u 5n 5n 0.5u 1.220703125u)
Vrst rst 0 PULSE(0 3.3 0 5n 5n 0.04u 20u)
Cs ns nb 0.5p
S1 ns vin phi1 0 swmod
S2 ns vcm phi2 0 swmod
S3 nb vcm phi1 0 swmod
S4 nb n1 phi2 0 swmod
Cf out n1 1p
Srst out n1 rst 0 swmod
Cl out 0 {var['cl']}
.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
.ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nb)=1.65
.tran 1n 14u
.control
run
set filetype=ascii
write lgsc_{varname}_{corner}_{vin_step_mv:+d}.raw v(out) v(n1) v(phi2)
.endc
.end
"""
    run_deck(f"tb_lgsc_{varname}_{corner}_{vin_step_mv:+d}.spice", body)
    rows = parse_ascii_raw(
        os.path.join(HERE, f"lgsc_{varname}_{corner}_{vin_step_mv:+d}.raw"), 4)

    def val_at(t, col=1):
        best = None
        for r in rows:
            if r[0] <= t:
                best = r[col]
            else:
                break
        return best

    # phi2 of cycle k: starts k*T+0.65u, ends +0.5u wide -> ends
    # k*T+1.15u. Settled value: next cycle phi1 mid (k+1)*T+0.3u
    # (output holds). Step at 2.5us lands in cycle 2 phi1.
    deltas, resids, ovs = [], [], []
    settled_prev = val_at(2 * T + 0.3e-6)
    for k in range(3, 9):
        t_phi2_end = k * T + 1.15e-6
        t_set = (k + 1) * T + 0.3e-6
        v_end = val_at(t_phi2_end)
        v_set = val_at(t_set)
        if v_end is None or v_set is None or settled_prev is None:
            continue
        deltas.append((v_set - settled_prev) * 1000)
        resids.append((v_end - v_set) * 1000)
        # peak during phi2 (0.65u..1.15u of cycle k) beyond settled
        seg = [r[1] for r in rows if k * T + 0.65e-6 <= r[0] <= t_phi2_end]
        if seg:
            if ideal >= 0:
                ovs.append((max(seg) - v_set) * 1000)
            else:
                ovs.append((v_set - min(seg)) * 1000)
        settled_prev = v_set
    return {"vin_step_mV": vin_step_mv, "ideal_mV": ideal,
            "deltas_mV": [round(d, 2) for d in deltas],
            "resid_mV": [round(r, 2) for r in resids],
            "ovs_mV": [round(o, 1) for o in ovs]}


def fmt(v):
    return "FAIL" if v is None else f"{v:.0f}"


def main():
    corners = [a for a in sys.argv[1:] if a in ("tt", "typical", "ss", "ff")]
    corners = ["typical" if c == "tt" else c for c in corners] or ["typical"]
    vnames = [a for a in sys.argv[1:] if a in VARIANTS] or \
        [v for v in VARIANTS if os.path.exists(os.path.join(HERE, VARIANTS[v]["ota"] + ".spice"))]
    for corner in corners:
        for vn in vnames:
            var = VARIANTS[vn]
            print(f"=== corner={corner} variant={vn} ota={var['ota']} "
                  f"Ibias={var['ibias']} CL={var['cl']} ===", flush=True)
            for smv in (100, 300, 500, -300, -500):
                r = follower_step(corner, vn, var, smv)
                print(f"  follower {smv:+d}mV: ovs={r['ovs_pct']:.1f}% "
                      f"t10mV={fmt(r['t_10mV'])}ns t1mV={fmt(r['t_1mV'])}ns "
                      f"t100ppm={fmt(r['t_100ppm'])}ns "
                      f"resid@400ns={r['resid400_mV']:+.2f}mV "
                      f"resid@550ns={r['resid550_mV']:+.2f}mV "
                      f"Idd={r['idd_uA'] if r['idd_uA'] is None else round(r['idd_uA'])}uA",
                      flush=True)
            for vmv in (200, 400, 600, 1000):
                r = scint_step(corner, vn, var, vmv)
                print(f"  SCint Vin+{vmv}mV (ideal {r['ideal_mV']:.0f}mV/cyc): "
                      f"deltas={r['deltas_mV']} phi2end_resid_mV={r['resid_mV']} "
                      f"ovs_mV={r['ovs_mV']}", flush=True)


if __name__ == "__main__":
    main()
