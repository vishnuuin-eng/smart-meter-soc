# DRC summary — mission033 (KLayout 0.30.14, gf180mcuD full deck, workers=1 threads=1)
Command: klayout030 -b -r ~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc
 -rd input=<gds> -rd report=<lyrdb> -rd variant=gf180mcuD -rd workers=1 -rd threads=1

| run | GDS | total | by rule |
|---|---|---|---|
| mission032 preserved log | ota_clean029_cells.gds | 4255 | CO.1 3836, CO.6 137, CO.8 137, DF.13_MV 103, DF.14_MV 34, density 8 |
| mission032 checkpoint claim (no log) | — | 1334 | CO.1 1052, CO.8 137, DF.13/14 137, density 8 |
| mission033 round1 | ota_clean029_cells_r1.gds | 148 | DF.13_MV 104, DF.14_MV 34, DCF.1a 2, DCF.1b 1, PL.8 1, M1.4/M2.4/M3.4/M4.4/M5.4/MT.3 1 ea |
| mission033 round2 | ota_clean029_cells_r2.gds | 10 | DCF.1a 2, DCF.1b 1, PL.8 1, M1.4/M2.4/M3.4/M4.4/M5.4/MT.3 1 ea (die-level density only) |

SHA256: gen_gds.py e4b107c1…292da; r1 GDS 723e0dea…d641; r2 GDS 678529fd…fad;
drc_r1.log 2f09a7e1…c480; drc_r2.log 14a66d05…661c.
Full logs: drc_r1.log, drc_r2.log; reports drc_r1.lyrdb, drc_r2.lyrdb (same dir).
