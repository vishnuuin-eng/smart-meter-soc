# Mission102 rerun
Requires GF180 PDK at ~/workspace/pdk/gf180mcuD and ngspice42 at
~/workspace/tools/ngspice42/usr/bin/ngspice (same as Mission101).
- Full sweep (26 tran + 3 buffer-noise decks, ~18 min, 4 parallel):
  `python3 scripts/run102.py`
- Final dummy variants: `python3 scripts/run102.py final`
- Long corner decks: `python3 scripts/run102.py corners`
- Probe (3 decks): `python3 scripts/run102.py probe`
Results merge into results/results102.json. Decks/logs/raw regenerated.
