# Mission109 rerun
Requires GF180 PDK at ~/workspace/pdk/gf180mcuD and ngspice42 at
~/workspace/tools/ngspice42/usr/bin/ngspice (same as Mission102-108).
Run from mission109_dac_flicker/:
- Anchors first: `python3 scripts/run109.py anchor`
  (x1 tt27 104.025uV, ss105 110.258uV must reproduce Mission106 exact)
- Decomposition/screen: `groups`, `screen`, `screen2`, `trim`, `retune`
- Chosen: `python3 scripts/run109.py chosen 10.22 7.46`
- Tran: `python3 scripts/run109.py tran` (~5min)
- Analysis: `python3 scripts/analyze109.py` (works from ZIP alone)
Quiet wrappers src/quiet_*.spice regenerated from PDK by run109.py,
excluded from ZIP. Tran raw excluded (regenerable); noise raw included.
scripts/run104.py copied from Mission106 (helpers).
