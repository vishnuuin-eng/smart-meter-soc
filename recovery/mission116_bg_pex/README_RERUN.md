# Rerun Mission116
Needs ngspice ~/workspace/tools/ngspice/bin/ngspice, GF180 PDK
~/workspace/pdk/gf180mcuD. Decks use absolute PDK paths.
1. python3 scripts/make_subset.py
2. python3 scripts/gen116.py  (regenerates A-L,G2/I2,G3/I3 decks;
   *_fix and G3_dyn_notch* decks are in decks/ as run)
3. bash scripts/run_par.sh <deck names...>  (parallel, slow: PEX
   tran decks ~1min each alone, 1.5 CPU shared)
4. python3 scripts/collect116.py -> results116.json
Probe (ZIP-alone, stdlib): python3 probe116.py
