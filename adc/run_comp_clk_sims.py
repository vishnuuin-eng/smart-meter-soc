#!/usr/bin/env python3
"""Verify comp_latch (dynamic latch comparator) and clkgen_no
(non-overlapping clock generator) with ngspice on GF180MCU.

Run from this directory:  python3 run_comp_clk_sims.py
Comparator: polarity + decision delay at Vid = +/-200mV, +/-20mV,
+/-5mV (tt/ss/ff, Vcm=1.65V); systematic offset by 1mV Vid sweep
(typical corner); CM range spot-checks at 1.2V / 2.1V (typical).
Clock gen: 819.2kHz in -> phi1/phi2 high widths, dead times,
overlap check, average supply current (tt/ss/ff).
Raw ascii files are written next to the decks.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"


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
    per = 1 + nvars
    return [toks[k + 1:k + per] for k in range(0, len(toks) - per + 1, per)]


def run_deck(name, body):
    path = os.path.join(HERE, name)
    with open(path, "w") as f:
        f.write(body)
    r = subprocess.run(["ngspice", "-b", name], cwd=HERE,
                       capture_output=True, text=True, timeout=600)
    log = r.stdout + r.stderr
    if "Error" in log:
        print(log[-2000:])
    return log


def comp_deck(corner, vid, vcm, tag):
    # clk: low (precharge) 0-0.5us, high (evaluate) 0.5-1.5us, low again
    body = f"""* comparator TB {tag} {corner} Vid={vid*1e3:.0f}mV Vcm={vcm}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
.include comp_latch.spice
Vdd vdd 0 3.3
Vinp inp 0 {vcm + vid/2}
Vinn inn 0 {vcm - vid/2}
Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n 1.0u 4u)
Vclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 1.0u 4u)
Vpb1 pb_t1 0 2.15
Vpb2 pb_t2 0 0.95
Xcmp inp inn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 comp_latch
Clp outp 0 20f
Clb outb 0 20f
.ic v(outp)=3.3 v(outb)=3.3
.tran 0.2n 2u
.control
run
set filetype=ascii
write comp_{tag}_{corner}.raw v(outp) v(outb) v(clk2) i(vdd)
.endc
.end
"""
    run_deck(f"tb_comp_{tag}_{corner}.spice", body)
    rows = parse_ascii_raw(os.path.join(HERE, f"comp_{tag}_{corner}.raw"), 5)
    # decision: at t=1.45us (end of eval) outp should be rail
    def val_at(t, col):
        best = None
        for r in rows:
            if r[0] <= t:
                best = r[col]
            else:
                break
        return best
    outp_end = val_at(1.45e-6, 1)
    # decision delay: clk rise at 0.5us -> |outp-outb| resolved > 1.65V
    t_dec = None
    for r in rows:
        if r[0] > 0.5e-6 and abs(r[1] - r[2]) > 1.65:
            t_dec = (r[0] - 0.5e-6) * 1e9
            break
    # eval supply charge 0.55us..1.45us -> avg current, energy/decision
    q = 0.0
    prev = None
    for r in rows:
        if prev is not None and 0.55e-6 <= r[0] <= 1.45e-6:
            q += -r[4] * (r[0] - prev[0])
        prev = r
    i_eval = q / 0.9e-6 * 1e6  # uA average over eval window (both stages on)
    return outp_end, t_dec, i_eval


def clkgen_deck(corner):
    body = f"""* clock gen TB {corner}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
.include clkgen_no.spice
Vdd vdd 0 3.3
Vclk clk 0 PULSE(0 3.3 0 2n 2n 0.6103515625u 1.220703125u)
Xcg clk phi1 phi2 vdd 0 clkgen_no
Cl1 phi1 0 30f
Cl2 phi2 0 30f
.tran 0.2n 6.2u
.control
run
set filetype=ascii
write clkgen_{corner}.raw v(phi1) v(phi2) v(clk) i(vdd)
.endc
.end
"""
    run_deck(f"tb_clkgen_{corner}.spice", body)
    rows = parse_ascii_raw(os.path.join(HERE, f"clkgen_{corner}.raw"), 5)
    # steady state: measure over cycles after t=2us
    T = 1.220703125e-6
    hi = {1: [], 2: []}
    overlap = 0
    # collect threshold crossings at 1.65V
    def crossings(col):
        ev = []
        prev = rows[0][col] > 1.65
        for r in rows:
            if r[0] < 2e-6:
                prev = r[col] > 1.65
                continue
            cur = r[col] > 1.65
            if cur != prev:
                ev.append((r[0], cur))
                prev = cur
        return ev
    widths = {}
    dead = []
    for col, name in [(1, "phi1"), (2, "phi2")]:
        ev = crossings(col)
        w = []
        for (t0, up), (t1, dn) in zip(ev, ev[1:]):
            if up and not dn:
                w.append((t1 - t0) * 1e9)
        widths[name] = w
    e1, e2 = crossings(1), crossings(2)
    # dead time: phi1 fall -> next phi2 rise, and phi2 fall -> next phi1 rise
    falls1 = [t for t, up in e1 if not up]
    rises2 = [t for t, up in e2 if up]
    falls2 = [t for t, up in e2 if not up]
    rises1 = [t for t, up in e1 if up]
    for f in falls1:
        nxt = [t for t in rises2 if t > f]
        if nxt:
            dead.append((nxt[0] - f) * 1e9)
    for f in falls2:
        nxt = [t for t in rises1 if t > f]
        if nxt:
            dead.append((nxt[0] - f) * 1e9)
    for r in rows:
        if r[0] > 2e-6 and r[1] > 1.65 and r[2] > 1.65:
            overlap += 1
    # avg supply current over 2us..6us
    q = 0.0
    prev = None
    for r in rows:
        if prev is not None and 2e-6 <= r[0] <= 6e-6:
            q += -r[4] * (r[0] - prev[0])
        prev = r
    i_avg = q / 4e-6 * 1e6
    return widths, dead, overlap, i_avg


def main():
    corners = ["typical", "ss", "ff"]
    print("== comparator: polarity / decision delay (Vcm=1.65V) ==")
    for c in corners:
        for vid in [0.2, 0.02, 0.005, -0.005, -0.02, -0.2]:
            tag = f"v{int(round(vid*1000)):+d}mV".replace("+", "p").replace("-", "m")
            outp, tdec, ieval = comp_deck(c, vid, 1.65, tag)
            ok = "OK " if (vid > 0) == (outp > 1.65) else "BAD"
            ts = f"{tdec:.0f}ns" if tdec is not None else "FAIL"
            print(f"[{c}] Vid={vid*1e3:+7.0f}mV outp={outp:.2f}V {ok} "
                  f"t_dec={ts} I_eval~{ieval:.0f}uA")
    print("== comparator: systematic offset sweep (typical, 1mV steps) ==")
    last_good = None
    for mv in range(-10, 11):
        tag = f"off{mv:+d}".replace("+", "p").replace("-", "m")
        outp, tdec, _ = comp_deck("typical", mv * 1e-3, 1.65, tag)
        if mv == -10 or (outp > 1.65) != (last_good is not None and last_good):
            print(f"  Vid={mv:+3d}mV -> outp={outp:.2f}V t_dec="
                  f"{tdec:.0f}ns" if tdec else f"  Vid={mv:+3d}mV -> outp={outp:.2f}V t_dec=FAIL")
        last_good = outp > 1.65
    print("== comparator: CM range spot-checks (typical, Vid=+20mV) ==")
    for vcm in [1.2, 2.1]:
        tag = f"cm{int(vcm*10)}"
        outp, tdec, ieval = comp_deck("typical", 0.02, vcm, tag)
        print(f"  Vcm={vcm}V outp={outp:.2f}V t_dec="
              f"{tdec:.0f}ns" if tdec else f"  Vcm={vcm}V outp={outp:.2f}V t_dec=FAIL")
    print("== clock generator (819.2kHz in) ==")
    for c in corners:
        widths, dead, ov, iavg = clkgen_deck(c)
        w1 = "/".join(f"{w:.0f}" for w in widths["phi1"])
        w2 = "/".join(f"{w:.0f}" for w in widths["phi2"])
        dmin = min(dead) if dead else float("nan")
        print(f"[{c}] phi1 hi(ns)={w1} phi2 hi(ns)={w2} "
              f"dead_min={dmin:.0f}ns overlap_pts={ov} Idd~{iavg:.1f}uA")


if __name__ == "__main__":
    main()
