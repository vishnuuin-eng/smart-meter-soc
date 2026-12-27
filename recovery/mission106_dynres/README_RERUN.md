# Mission106 rerun
Requires GF180 PDK at ~/workspace/pdk/gf180mcuD and ngspice42 at
~/workspace/tools/ngspice42/usr/bin/ngspice (same as Mission102-105).
Run from mission106_dynres/:
- Anchors first: `python3 scripts/run106.py anchor`
  (x1 tt27 104.025uV, ss105 110.258uV must reproduce Mission105 exact)
- Group spectra: `python3 scripts/run106.py groups` then `resid`
- Offset injection: `python3 scripts/run106.py offset` then `offset2`
  (tran decks, ~15min on 1.5 cores)
- Analysis: `python3 scripts/analyze106.py`
  (works from ZIP alone: noise raw + results106.json included)
Quiet/offset wrappers src/quiet_*.spice are regenerated from the PDK
by run106.py and excluded from the ZIP. Tran raw excluded (59MB,
regenerable). scripts/run104.py + run105.py copied from Mission105.
