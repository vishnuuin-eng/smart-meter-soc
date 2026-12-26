#!/usr/bin/env python3
"""Mission094-B3: endpoint-code range via startup tran (gear, r50)
where OP decks fell into alternate solver states (ss-40/tt-40/ss27
code255, dac9 ff105 code511, base ss-40 centre). Tran-reached vref
is the operational range evidence; OP alternate state noted [U]."""
import sys, json
sys.path.insert(0, 'scripts')
from common094 import *
from run094_trim_wide import INC, VARIANTS
import numpy as np

CASES = [("wide2", "ss", -40, 255), ("wide2", "ss", -40, 128), ("wide2", "tt", -40, 255),
         ("wide2", "ss", 27, 255), ("wide15", "ss", -40, 255), ("base", "ss", -40, 128),
         ("base", "ss", -40, 255), ("dac9", "ff", 105, 511), ("dac9", "ff", 105, 256)]

def job(spec):
    variant, corner, temp, cc = spec
    name = f"end094_{variant}_{corner}{temp}_c{cc}"
    sub, params, bits, centre, _ = VARIANTS[variant]
    csv = M / f"raw/{name}.csv"
    d = (hdr(LIB[corner], temp) +
         ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n" + INC +
         body(temp, const_code=cc, ptat_code=32,
              vdd_src="PWL(0 0 50u 3.3 200u 3.3)", loads=TRAN_LOADS,
              dac_sub=sub, dac_params=params, dac_bits=bits) +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran 0.5u 200u 0 0.5u uic\n"
         f".control\nrun\nwrdata {csv} v(vref) v(xbg.nb) v(xbg.st) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv, timeout=900)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-400:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vref, nb, st, idd = [a[:, 1 + 2 * i] for i in range(4)]
    late = t > 150
    return name, dict(variant=variant, corner=corner, temp=temp, code=cc,
        vref_final=float(np.median(vref[late])),
        vref_pp_mV=float((vref[late].max() - vref[late].min()) * 1e3),
        nb_peak_over_mV=float((nb.max() - np.median(nb[late])) * 1e3),
        idd_uA=float(-np.median(idd[late]) * 1e6))

if __name__ == "__main__":
    res = parallel(CASES, job, workers=4)
    for spec in CASES:
        name = f"end094_{spec[0]}_{spec[1]}{spec[2]}_c{spec[3]}"
        print(name, res[name], flush=True)
    json.dump(res, open(M / "results/endpoint_tran094.json", "w"), indent=1)
    print("ENDPOINT094_DONE")
