# Mission111 rerun
Requires GF180 PDK ~/workspace/pdk/gf180mcuD, ngspice42
~/workspace/tools/ngspice42/usr/bin/ngspice.
export BG111_VARIANT=r2s15:r2pplus:0.15:6.405:14.705:0.9381
python3 scripts/run111.py curv3   # curvature sweep (alpha .12-.25)
python3 scripts/run111.py anchor  # gains chosen r2s15
python3 scripts/run111.py ffchk   # ff105 32 seeds
python3 scripts/run111.py noise   # static noise tt27/ss105
python3 scripts/run111.py trim    # full 128 trim MC (~45min)
python3 scripts/run096.py fold111 # PGA fold variants+MC (67 decks)
python3 scripts/analyze111.py     # trim+fold summary from results/raw
Raw excluded from ZIP (regenerable); decks/logs/results included.
