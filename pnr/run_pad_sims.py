#!/usr/bin/env python3
"""Milestone 5ag: characterise gf180mcu_ocd_io__bi_t / in_c / in_s by
transistor simulation, to wire the pad ring from measured behaviour
(CS, PDRV, SL, PU/PD semantics are undocumented in the open PDK).

Tests (tt, 3.3 V):
 1. Input mode (IE=1, OE=0): PAD ramp 0->3.3->0, Y threshold +
    hysteresis for CS=0 and CS=1 (bi_t), and in_c / in_s.
 2. Output mode (OE=1, IE=0): PAD forced to 0.4 / 2.9 V, drive
    current for PDRV=00/01/10/11 (A=1 sourcing, A=0 sinking).
 3. PU/PD: PAD forced mid-rail, pull current with PU=1 / PD=1.
 4. Slew: A step into 10 pF, 10-90% rise for SL=0 / SL=1.
"""
import os, subprocess, sys, tempfile

PDK = os.path.expanduser("~/workspace/pdk/gf180mcuD")
NG = os.environ.get("NGSPICE", "/tmp/ngsp/usr/bin/ngspice")
ENV = dict(os.environ, LD_LIBRARY_PATH="/tmp/ngsp/usr/lib/x86_64-linux-gnu")

HEADER = f"""* pad characterisation 5ag
.include {PDK}/libs.tech/ngspice/design.ngspice
.lib {PDK}/libs.tech/ngspice/sm141064.ngspice typical
.lib {PDK}/libs.tech/ngspice/sm141064.ngspice diode_typical
.lib {PDK}/libs.tech/ngspice/sm141064.ngspice res_typical
.lib {PDK}/libs.tech/ngspice/sm141064.ngspice moscap_typical
.lib {PDK}/libs.tech/ngspice/sm141064.ngspice mimcap_typical
.include {PDK}/libs.ref/gf180mcu_ocd_io/spice/gf180mcu_ocd_io.spice
Vdvdd dvdd 0 3.3
Vdvss dvss 0 0
Vvdd vdd 0 3.3
Vvss vss 0 0
"""


def run(deck):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "tb.spice")
        open(p, "w").write(deck)
        r = subprocess.run([NG, "-b", p], capture_output=True, text=True,
                           env=ENV, timeout=600)
        return r.stdout + r.stderr


def parse_wrdata(out, path):
    rows = []
    for line in open(path):
        v = [float(x) for x in line.split()]
        rows.append(v)
    return rows


def input_ramp(cell, extra):
    """Ramp PAD up then down; return (Vth_up, Vth_down) at Y=1.65."""
    with tempfile.TemporaryDirectory() as d:
        dat = os.path.join(d, "ramp.dat")
        if cell == "bi_t":
            inst = (f"Xpad a cs dvdd dvss ie oe pad pd pdrv0 pdrv1 pu sl "
                    f"vdd vss y gf180mcu_ocd_io__bi_t\n"
                    f"Va a 0 0\nVie ie 0 3.3\nVoe oe 0 0\n"
                    f"Vpdrv0 pdrv0 0 0\nVpdrv1 pdrv1 0 0\nVsl sl 0 0\n"
                    f"Vcs cs 0 {extra}\n")
        else:
            inst = (f"Xpad dvdd dvss pad pd pu vdd vss y "
                    f"gf180mcu_ocd_io__{cell}\n")
        deck = HEADER + inst + f"""Vpu pu 0 0
Vpd pd 0 0
Vpad pad 0 PWL(0 0 10u 3.3 20u 0)
Cy y 0 0.05p
.tran 20n 20u
.control
run
wrdata {dat} v(pad) v(y)
.endc
.end
"""
        run(deck)
        rows = parse_wrdata(None, dat)  # t pad t y
        up = down = None
        for i in range(1, len(rows)):
            t, pad, y = rows[i][0], rows[i][1], rows[i][3]
            py = rows[i - 1][3]
            if t < 10e-6 and py < 1.65 <= y and up is None:
                up = pad
            if t > 10e-6 and py > 1.65 >= y and down is None:
                down = pad
        return up, down


def drive_current(pdrv, a, vpad):
    deck = HEADER + f"""Xpad a cs dvdd dvss ie oe pad pd pdrv0 pdrv1 pu sl vdd vss y gf180mcu_ocd_io__bi_t
Va a 0 {a}
Vcs cs 0 0
Vie ie 0 0
Voe oe 0 3.3
Vpu pu 0 0
Vpd pd 0 0
Vsl sl 0 0
Vpdrv0 pdrv0 0 {3.3 if pdrv & 1 else 0}
Vpdrv1 pdrv1 0 {3.3 if pdrv & 2 else 0}
Vpad pad 0 {vpad}
.op
.control
run
print i(Vpad)
.endc
.end
"""
    out = run(deck)
    for line in out.splitlines():
        if "i(vpad)" in line.lower():
            return float(line.split("=")[1])
    raise RuntimeError(out[-2000:])


def pull_current(which):
    deck = HEADER + f"""Xpad a cs dvdd dvss ie oe pad pd pdrv0 pdrv1 pu sl vdd vss y gf180mcu_ocd_io__bi_t
Va a 0 0
Vcs cs 0 0
Vie ie 0 1
Voe oe 0 0
Vpu pu 0 {3.3 if which == 'pu' else 0}
Vpd pd 0 {3.3 if which == 'pd' else 0}
Vsl sl 0 0
Vpdrv0 pdrv0 0 0
Vpdrv1 pdrv1 0 0
Vpad pad 0 1.65
.op
.control
run
print i(Vpad)
.endc
.end
"""
    out = run(deck)
    for line in out.splitlines():
        if "i(vpad)" in line.lower():
            return float(line.split("=")[1])
    raise RuntimeError(out[-2000:])


def slew(sl):
    with tempfile.TemporaryDirectory() as d:
        dat = os.path.join(d, "slew.dat")
        deck = HEADER + f"""Xpad a cs dvdd dvss ie oe pad pd pdrv0 pdrv1 pu sl vdd vss y gf180mcu_ocd_io__bi_t
Va a 0 PULSE(0 3.3 100n 1n 1n 1u 2u)
Vcs cs 0 0
Vie ie 0 0
Voe oe 0 3.3
Vpu pu 0 0
Vpd pd 0 0
Vsl sl 0 {sl}
Vpdrv0 pdrv0 0 0
Vpdrv1 pdrv1 0 0
Cpad pad 0 10p
.tran 0.5n 600n
.control
run
wrdata {dat} v(pad)
.endc
.end
"""
        run(deck)
        rows = parse_wrdata(None, dat)
        t10 = t90 = None
        for t, v in [(r[0], r[1]) for r in rows]:
            if t10 is None and v >= 0.33:
                t10 = t
            if t90 is None and v >= 2.97:
                t90 = t
        return (t90 - t10) * 1e9 if t10 and t90 else None


if __name__ == "__main__":
    for cs in (0, 3.3):
        up, down = input_ramp("bi_t", cs)
        print(f"bi_t CS={cs}: Vth_up={up:.3f} Vth_down={down:.3f} "
              f"hyst={(up-down)*1000:.0f} mV")
    for cell in ("in_c", "in_s"):
        up, down = input_ramp(cell, 0)
        print(f"{cell}: Vth_up={up:.3f} Vth_down={down:.3f} "
              f"hyst={(up-down)*1000:.0f} mV")
    for pdrv in range(4):
        src = drive_current(pdrv, 3.3, 2.9)   # i(Vpad)>0: pad sourcing
        snk = drive_current(pdrv, 0, 0.4)     # i(Vpad)<0: pad sinking
        print(f"bi_t PDRV={pdrv:02b}: source@2.9V={src*1e3:.2f} mA "
              f"sink@0.4V={-snk*1e3:.2f} mA")
    print(f"PU current @1.65V: {pull_current('pu')*1e6:.1f} uA (into pad)")
    print(f"PD current @1.65V: {pull_current('pd')*1e6:.1f} uA (into pad)")
    for sl in (0, 3.3):
        print(f"bi_t SL={sl}: rise 10-90% into 10pF = {slew(sl):.1f} ns")
