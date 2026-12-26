# Mission096 PGA only close
2026-12-26 GF180 3.3V schematic only, no push, production HOLD, ≤105C.
PGA (mission096_pga/REPORT.md): real-resistor recentre sweep + asym variants;
chosen w1.25, clockgen iref15uA, Rf scale1.0 (L182.286u): nominal gain
-0.505..+0.805%, asym max0.242% (margin0.258pp), ripple≤29.8mVpp, fold0.5076uV.
Larger MC n=8/corner (32): 0 gain/asym fails, asym max0.252%, gain -0.692..+0.915%.
THD tt27 0.042% ss105 0.049% @20mVpk. Failures retired 2 schematic-level,
0 fully qualified: fold MC max0.5484/0.55 thin, ss105 offset sd364uV, ff oxide3.64V,
Pelgrom scenario, layout/PEX owed. AFE NOT closed. Next: LDO one-by-one.
