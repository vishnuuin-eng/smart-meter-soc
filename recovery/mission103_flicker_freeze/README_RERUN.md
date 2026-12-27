# Mission103 rerun
Requires GF180 PDK at ~/workspace/pdk/gf180mcuD and ngspice42 at
~/workspace/tools/ngspice42/usr/bin/ngspice (same as Mission102).
- Noise decks: `python3 scripts/run103.py noise`
- Tran decks: `python3 scripts/run103.py tran`
- System proof: `python3 scripts/analyze103.py`
Results in results/results103.json + results/system103.json.
Raw tran CSVs excluded from ZIP (regenerable, ~17MB).
