#!/usr/bin/env python3
"""CP003-07 extracted cap ratio vs 2.000 target.
Model C from PDK params used in CP002 audit: carea=1.99 fF/um^2,
cperi=0.2383 fF/um (perimeter 4w). PEX plate-plate fringe caps parsed
from cap_array_conn_pex.spice are added as a second, labelled estimate
(fringe may partially overlap model perimeter term; both reported)."""
import re, pathlib
here = pathlib.Path(__file__).resolve().parent.parent / "layout_test"
pex = (here / "cap_array_conn_pex.spice").read_text()
caps = {}
for m in re.finditer(r"^C\w+ (\S+) (\S+) ([\d.]+)f", pex, re.M):
    caps[frozenset((m.group(1), m.group(2)))] = float(m.group(3))
def model(w): return 1.99 * w * w + 0.9532 * w  # fF
for name, w, top, bot in [("Cs", 31.6, "cs_top", "cs_bot"),
                          ("Cd", 31.6, "cd_top", "cd_bot"),
                          ("Cf", 44.79, "cf_top", "cf_bot"),
                          ("Cf_old_44.7", 44.7, None, None)]:
    fringe = caps.get(frozenset((top, bot)), 0.0) if top else 0.0
    print(f"{name}: w={w}um model={model(w):.2f}fF pex_fringe={fringe:.3f}fF "
          f"total_est={model(w)+fringe:.2f}fF")
cs, cf = model(31.6), model(44.79)
cs_t = cs + caps[frozenset(("cs_top", "cs_bot"))]
cf_t = cf + caps[frozenset(("cf_top", "cf_bot"))]
print(f"ratio model-only Cf/Cs = {cf/cs:.5f} (target 2.000, err {(cf/cs/2-1)*100:+.3f}%)")
print(f"ratio model+PEX-fringe = {cf_t/cs_t:.5f} (err {(cf_t/cs_t/2-1)*100:+.3f}%)")
print(f"ratio old Cf44.7 model-only = {model(44.7)/cs:.5f} (CP002: 1.992)")
for k in sorted(caps, key=lambda s: sorted(s)):
    print("PEX cap", " ".join(sorted(k)), f"{caps[k]:.3f} fF")
