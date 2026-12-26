#!/usr/bin/env python3
"""Mission090-B nominal PTAT DAC characterization.
Phase A (standk=4.8 after centering iteration; standk=4.0 first pass
results in results/nominal090_standk4.json): tt/ss/ff x -40/27/85/105
x ptat code 0/32/63, const128. Slope LSB, span, mid-code slope/offset,
Idd. Const DAC extremes tt27 sanity."""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common090 import M, deck_op, run_jobs

jobs = [(f"nom_{c}_{t}_p{p}", deck_op(c, t, ptat_code=p))
        for c in ("tt", "ss", "ff") for t in (-40, 27, 85, 105) for p in (0, 32, 63)]
jobs += [(f"nom_tt_27_c{code}", deck_op("tt", 27, const_code=code)) for code in (0, 255)]
res = run_jobs(jobs)
out = {"raw": res, "summary": {}}
for c in ("tt", "ss", "ff"):
    s = {}
    for p in (0, 32, 63):
        V = [res[f"nom_{c}_{t}_p{p}"]["v(vref)"] for t in (-40, 27, 85, 105)]
        s[f"ptat{p}"] = dict(vref={str(t): v for t, v in zip((-40, 27, 85, 105), V)},
                             slope27_85_uVK=(V[2] - V[1]) / 58 * 1e6,
                             idd27_uA=-res[f"nom_{c}_27_p{p}"]["i(vdd)"] * 1e6)
    s["slope_lsb_uVK"] = (s["ptat63"]["slope27_85_uVK"] - s["ptat0"]["slope27_85_uVK"]) / 63
    s["lsb_mV_27"] = (res[f"nom_{c}_27_p63"]["v(vref)"] - res[f"nom_{c}_27_p0"]["v(vref)"]) / 63 * 1e3
    s["span_mV_27"] = (res[f"nom_{c}_27_p63"]["v(vref)"] - res[f"nom_{c}_27_p0"]["v(vref)"]) * 1e3
    out["summary"][c] = s
    print(c, "mid slope", round(s["ptat32"]["slope27_85_uVK"], 2),
          "slopeLSB", round(s["slope_lsb_uVK"], 3), "LSB mV27", round(s["lsb_mV_27"], 4),
          "v27mid", round(s["ptat32"]["vref"]["27"], 6),
          "idd27", round(s["ptat32"]["idd27_uA"], 1))
json.dump(out, open(M / "results/nominal090.json", "w"), indent=1)
print("NOMINAL090_DONE")
