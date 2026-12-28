# Mission110 rerun
Requires GF180 PDK ~/workspace/pdk/gf180mcuD, ngspice42
~/workspace/tools/ngspice42/usr/bin/ngspice.
python3 scripts/run110.py anchor   # OP 1.207451 tt27 exact
python3 scripts/run110.py trim     # full MC chosen (~1h, deck-cached)
python3 scripts/run110.py trim_bcurv # fix subset s14+Bcurv
python3 scripts/run110.py startup  # ff-40 x1/x2/x4 (~30min)
python3 scripts/analyze110.py      # decision arithmetic, ZIP alone
Raw CSV excluded (regenerable); decks/logs/results included.
