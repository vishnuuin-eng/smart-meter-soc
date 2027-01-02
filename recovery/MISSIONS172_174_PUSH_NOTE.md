# Missions 172-174 push note

Curated UTF-8 snapshot pushed 2027-01-02 at owner instruction to smart-meter-soc and private ai-analog-engineer-research, same tree both repos.
Mission 172: interface RTL candidate (91/136 ports, TB 23/23 PASS, 19,307 um2, production RTL untouched, not integrated into chip_top); digital reroute FAILED to re-close, 4,562 cells in analog voids sealed by M4/M5 blockage.
Mission 173: global placement relief fixed notch trap (NE/NW violations only 35) but DRT not re-closed, best 5,966->356, second pass plateau 636, 601/636 inside analog bbox, south-pad escape bottleneck; antenna/RCX STA not rerun, analog_if unintegrated.
Mission 174: corridor audit + reserve all traffic (48 BG fence + 43 north interface + PDN + sense; south fence 16->32 um needed; 318/356 violations inside BG); DRT still not re-closed, reserve raised density 0.49->0.53; south pad move recommended next.
Production baseline unchanged, manifest enforcement off (REQUIRE_MANIFEST off), production HOLD, BG x2 unchanged, 0 fully qualified.
Binaries/huge/raw files excluded below; mission ZIPs remain local in goal workspace for regeneration (verify SHA-256).

## Mission 172
- ZIP: AEIC-AUTONOMY172-2027-01-01.zip
- SHA-256: 7a84784667b7883bc7c3c237b2bf4eedc1ed5a1ca710439b8e688be44d983c14
- Staged: 40 files
- Excluded: 1 files
  - recovery/mission172_digital_reroute/mission172_reroute.png (407831 B, binary)

## Mission 173
- ZIP: AEIC-AUTONOMY173-2027-01-01.zip
- SHA-256: 90d9cc41b44edd1a5bf6f3c6bfd3faef29a2b298ef2e6a3a31738448c2889a61
- Staged: 9 files
- Excluded: 3 files
  - recovery/mission173_placement_reroute/mission173_reroute.png (607399 B, binary)
  - recovery/mission173_placement_reroute/candidate/run173a_derate0.log (8658615 B, huge >4MB)
  - recovery/mission173_placement_reroute/candidate/run173d.log (8675633 B, huge >4MB)

## Mission 174
- ZIP: AEIC-AUTONOMY174-2027-01-02.zip
- SHA-256: 739ffdf166616fb84c4e6132019ac9bac8efa38032385d09971c39ba6cda80fe
- Staged: 38 files
- Excluded: 1 files
  - recovery/mission174_corridor/mission174_corridor.png (91715 B, binary)
