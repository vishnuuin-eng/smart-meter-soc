#!/usr/bin/env python3
"""Decompose chop-cold BBM20 signed pair-avg vs ideal nb / nd asymmetry.
Combines mission004/005 recorded points [M] with mission007 new sweep [M].
Linear interpolation only between measured neighbours; no extrapolation
claim beyond bracketing. Writes analysis.json."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
# recorded BBM20 cold points: nb_V, signed pair mean uV, asym mean mV
recorded = [
    (1.520, 279.85, -8.51),    # mission005
    (1.791, -852.08, -209.45), # mission004 bbm20+idealnb1791
]
raw = json.loads((HERE / "chop_auth_raw.json").read_text())
new = [(v["nb_V"], v["pair_avg_signed_mean_uv"], v["asym_mean_mV"])
       for v in raw["chop_new"].values()]
pts = sorted(recorded + new)
def interp_cross(pts, level):
    for (x0, y0, _), (x1, y1, _) in zip(pts, pts[1:]):
        if (y0 - level) * (y1 - level) <= 0 and y0 != y1:
            return x0 + (level - y0) * (x1 - x0) / (y1 - y0)
    return None
slopes = [dict(nb_range=[a[0], b[0]],
               dE_dnb_uV_per_V=(b[1]-a[1])/(b[0]-a[0]),
               dE_dasym_uV_per_mV=(b[1]-a[1])/(b[2]-a[2]) if b[2] != a[2] else None,
               dasym_dnb_mV_per_V=(b[2]-a[2])/(b[0]-a[0]))
          for a, b in zip(pts, pts[1:])]
out = dict(points=[dict(nb_V=x, pair_signed_mean_uV=y, asym_mean_mV=z) for x, y, z in pts],
           monotonic_decreasing=all(b[1] < a[1] for a, b in zip(pts, pts[1:])),
           zero_crossing_nb_V_interp=interp_cross(pts, 0.0),
           plus500_crossing_nb_V_interp=interp_cross(pts, 500.0),
           minus500_crossing_nb_V_interp=interp_cross(pts, -500.0),
           slopes=slopes)
# pass window width vs natural cold nb excursion 1.458(tt)->1.791(cold)
lo, hi = out["plus500_crossing_nb_V_interp"], out["minus500_crossing_nb_V_interp"]
if hi: out["pass_window_upper_nb_V"] = hi
print(json.dumps(out, indent=1))
(HERE / "analysis.json").write_text(json.dumps(out, indent=1))
