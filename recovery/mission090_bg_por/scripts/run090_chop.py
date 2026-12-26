#!/usr/bin/env python3
"""Mission090-B chopped-core bounded check (chopped MC owed from 089).
bg061_chop (servo input+drain chop, chopw=5u, 100kHz) + const128 +
ptat32 + Bcurv, tran 200us, vref avg/ripple over last 50us.
Decks: tt27 nominal, tt27 mismatch seeds101/102, ss105 nominal.
n=2 mismatch seeds is NOT a chopped MC qualification - it only checks
chop operation/ripple with trim DACs present. Full chopped MC
(n>=30/corner, trim codes per seed) remains owed; stated in REPORT.
Note bg061_chop r2poly=574u default (not 578) and no diode-floor
output device difference vs donly: absolute vref not directly
comparable to donly nominal; ripple/avg stability is the metric."""
import sys, json, pathlib, subprocess, concurrent.futures, re
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common090 import M, NG, LIB, hdr, BGINC, h_shape, C_RATIO, dac_lines, LOADS

def deck(corner, temp, mismatch=0, seed=None):
    cpins, cvs = dac_lines(128, "s", 8)
    tpins, tvs = dac_lines(32, "t", 6)
    gen = f"Bcurv vdd vref I={{-{C_RATIO:.8g}*{h_shape(temp):.8g}*i(vsibp)}}\n"
    return (hdr(LIB[corner], temp, mismatch, 0, seed) + BGINC +
            "Vdd vdd 0 3.3\n"
            "Vclk clk 0 PULSE(0 3.3 5u 2n 2n 5u 10u)\n"
            "Vclkb clkb 0 PULSE(3.3 0 5u 2n 2n 5u 10u)\n"
            f"Xbg vdd 0 vref ibp ibn icp1 icn2 clk clkb bg061_chop chopw=5u\n{LOADS}"
            f"Xdac vdd 0 vref {cpins} bg068_dac\n{cvs}"
            f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}"
            ".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36\n"
            ".tran 0.1u 200u 0 0.1u\n"
            ".meas tran vref_avg avg v(vref) from=150u to=200u\n"
            ".meas tran vref_max max v(vref) from=150u to=200u\n"
            ".meas tran vref_min min v(vref) from=150u to=200u\n"
            ".meas tran idd_avg avg i(vdd) from=150u to=200u\n.end\n")

def run_one(job):
    name, d = job
    (M / f"decks/{name}.spice").write_text(d)
    try:
        r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=1200)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "TIMEOUT"
    (M / f"logs/{name}.log").write_text(out)
    res = {}
    for k in ("vref_avg", "vref_max", "vref_min", "idd_avg"):
        mm = re.search(k + r"\s*=\s*([-+.0-9eE]+)", out)
        res[k] = float(mm.group(1)) if mm else None
    if res["vref_max"] is not None:
        res["ripple_pp_mV"] = (res["vref_max"] - res["vref_min"]) * 1e3
    return name, res

if __name__ == "__main__":
    jobs = [("chop_tt27_nom", deck("tt", 27)),
            ("chop_tt27_s101", deck("tt", 27, 1, 101)),
            ("chop_tt27_s102", deck("tt", 27, 1, 102)),
            ("chop_ss105_nom", deck("ss", 105))]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        res = dict(ex.map(run_one, jobs))
    for k, v in res.items(): print(k, v)
    json.dump(res, open(M / "results/chop090.json", "w"), indent=1)
    print("CHOP090_DONE")
