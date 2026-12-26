# Rerun (from ZIP alone, plus GF180 PDK + ngspice)

Unzip, then:
  cd recovery
  M097_BASE=$PWD NGSPICE=<ngspice> GF180_NGSPICE_PDK=<gf180mcuD/libs.tech/ngspice> \
    python3 mission097_ldo/scripts/run097.py probe
Phases: probe screen_peak2 screen_peak3 screen_pre screen_cmp div_mc qual
tran mc_final final_check. Note: harness caches by logs/<name>.log; delete
logs/raw for a phase to force rerun. Raw CSVs and logs are excluded from
the ZIP (regenerable); results JSON and decks are included.
