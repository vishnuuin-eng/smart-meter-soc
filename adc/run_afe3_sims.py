#!/usr/bin/env python3
"""3-channel AFE verification (milestone 5ap): afe3.spice -- V /
I-phase / I-neutral 2nd-order SC sigma-delta channels sharing one
bandgap, one Vcm/DAC divider+decap, shared comparator bias.
Inputs held at distinct DC offsets (+200/-200/+100 mV) so density
error per channel exposes shared-reference crosstalk. Variants:
  div35   shared divider at 1ch current 35uA, decap x3 (90p/45p)
  div105  divider 105uA (Rth/3), decap x3 -- same tau as 1ch
  div35s  35uA, 1ch decap (30p/15p) -- unscaled reference
Winner re-run at ss/ff (also closes the 5x ss/ff re-run gap for
the 35uA-class divider). Run: python3 run_afe3_sims.py [id ...]
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
MOS = {"tt": "typical", "ss": "ss", "ff": "ff"}
BJT = {"tt": "bjt_typical", "ss": "bjt_ss", "ff": "bjt_ff"}
RES = {"tt": "res_typical", "ss": "res_ss", "ff": "res_ff"}
T = 1.220703125e-6
VCM, VDAC = 1.65, 0.4
OFFS = {"v": 200, "i": -200, "n": 100}
VARS = ["v(bitv)", "v(biti)", "v(bitn)", "v(xafe.vcm)", "v(xafe.vdacp)",
        "v(xafe.vdacn)", "v(xafe.xchv.out)", "v(xafe.xchi.out)",
        "v(xafe.xchn.out)", "i(vdd)"]
VARIANTS = {
    "div35": "rdout=35.7k rdinn=11.4k cdvcm=90p cdvdac=45p",
    "div105": "rdout=11.9k rdinn=3.8k cdvcm=90p cdvdac=45p",
    "div35s": "rdout=35.7k rdinn=11.4k cdvcm=30p cdvdac=15p",
}


def parse_ascii_raw(path):
    with open(path) as f:
        txt = f.read()
    nvars = None
    for line in txt.splitlines():
        if line.startswith("No. Variables:"):
            nvars = int(line.split(":")[1])
            break
    toks = []
    for t in txt[txt.index("Values:") + 7:].split():
        for part in t.split(","):
            try:
                toks.append(float(part))
            except ValueError:
                pass
    per = 1 + nvars  # index + time + vars (as run_mod2_sims.py)
    return [toks[k + 1:k + per]
            for k in range(0, len(toks) - per + 1, per)]


def at_time(ts, vs, t):
    lo, hi = 0, len(ts) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if ts[mid] < t:
            lo = mid + 1
        else:
            hi = mid
    return vs[lo]


def test(tid, corner, variant):
    name, raw = f"tb_afe3_{tid}.spice", f"afe3_{tid}.raw"
    body = (f"afe3 {tid}\n"
            f".include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {MOS[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {BJT[corner]}\n"
            f".lib {PDK}/sm141064.ngspice {RES[corner]}\n"
            ".options temp=25\n"
            ".include bias_gen_lp.spice\n.include bandgap.spice\n"
            ".include bias_gen.spice\n.include ota_fc_v2.spice\n"
            ".include ota_fc_v3.spice\n.include comp_latch.spice\n"
            ".include clkgen_no.spice\n.include sd_mod2.spice\n"
            ".include afe3.spice\n"
            ".model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)\n"
            "Vdd vdd 0 PULSE(0 3.3 1u 20u 20u 3m 6m)\n"
            "Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 0.534057617u 1.220703125u)\n"
            "Vphi2 phi2 0 PULSE(0 3.3 0.610351562u 2n 2n 0.534057617u 1.220703125u)\n"
            "Vclk2 clk2 0 PULSE(0 3.3 0.686645508u 2n 2n 0.381469727u 1.220703125u)\n"
            "Ven en 0 PULSE(0 3.3 0.991821289u 2n 2n 0.076293945u 1.220703125u)\n"
            "Vrst rst 0 PULSE(0 3.3 100u 5n 5n 0.04u 3m)\n"
            f"Xafe vinv vini vinn rst phi1 phi2 clk2 en bitv biti bitn vdd 0 "
            f"afe3 params: {VARIANTS[variant]}\n"
            + "".join(f"Vin{c} vin{c} 0 {VCM + o/1000.0}\n"
                      for c, o in OFFS.items())
            + f".tran 1n 350u\n.control\nrun\nset filetype=ascii\n"
              f"write {raw} {' '.join(VARS)}\n.endc\n.end\n")
    with open(os.path.join(HERE, name), "w") as f:
        f.write(body)
    r = subprocess.run(["ngspice", "-b", name], cwd=HERE,
                       capture_output=True, text=True, timeout=1800)
    log = r.stdout + r.stderr
    if "error" in log.lower():
        print(f"[{tid}] ngspice log tail:\n", log[-1500:])
    rows = parse_ascii_raw(os.path.join(HERE, raw))
    cols = {"t": [r[0] for r in rows]}
    for i, vn in enumerate(VARS):
        cols[vn] = [r[i + 1] for r in rows]
    out = {"id": tid, "corner": corner, "variant": variant}
    for c, o in OFFS.items():
        bits, k = [], int(180e-6 / T)
        while k * T + 0.3e-6 <= 340e-6:
            bits.append(1 if at_time(cols["t"], cols[f"v(bit{c})"],
                                     k * T + 0.3e-6) > 1.65 else 0)
            k += 1
        dens = sum(bits) / len(bits)
        expect = 0.5 * (1 - (o / 1000.0) / VDAC)
        # density -> recovered input offset, mV error
        rec = (1 - 2 * dens) * VDAC * 1000
        out[c] = (dens, expect, rec - o)
    sel = [i for i, t in enumerate(cols["t"]) if 300e-6 <= t <= 350e-6]
    imean = sum(-cols["i(vdd)"][i] for i in sel) / len(sel)
    vcm = [cols["v(xafe.vcm)"][i] for i in sel]
    # vcm error at decision instant (en rise = cycle start +0.992u)
    derr = []
    k = int(300e-6 / T)
    while k * T + 0.992e-6 <= 350e-6:
        derr.append(at_time(cols["t"], cols["v(xafe.vcm)"],
                            k * T + 0.992e-6) - VCM)
        k += 1
    out.update(idd_uA=imean * 1e6, p_mW=3.3 * imean * 1e3,
               vcm_min=min(vcm), vcm_max=max(vcm),
               vcm_dec_err_mV=(min(derr) * 1000, max(derr) * 1000))
    print(f"[{tid}] {corner} {variant}: " +
          " ".join(f"{c} dens={out[c][0]:.3f}/exp{out[c][1]:.3f} "
                   f"err={out[c][2]:+.1f}mV" for c in OFFS) +
          f" Idd={out['idd_uA']:.0f}uA P={out['p_mW']:.2f}mW "
          f"vcm=[{out['vcm_min']:.3f},{out['vcm_max']:.3f}] "
          f"vcm@dec err=[{out['vcm_dec_err_mV'][0]:+.1f},"
          f"{out['vcm_dec_err_mV'][1]:+.1f}]mV", flush=True)
    return out


TESTS = {
    "tt_div35": lambda: test("tt_div35", "tt", "div35"),
    "tt_div105": lambda: test("tt_div105", "tt", "div105"),
    "tt_div35s": lambda: test("tt_div35s", "tt", "div35s"),
    "ss_div35": lambda: test("ss_div35", "ss", "div35"),
    "ff_div35": lambda: test("ff_div35", "ff", "div35"),
    "ss_div105": lambda: test("ss_div105", "ss", "div105"),
    "ff_div105": lambda: test("ff_div105", "ff", "div105"),
}

if __name__ == "__main__":
    for tid in (sys.argv[1:] or list(TESTS)):
        print(f"=== {tid} ===", flush=True)
        TESTS[tid]()
