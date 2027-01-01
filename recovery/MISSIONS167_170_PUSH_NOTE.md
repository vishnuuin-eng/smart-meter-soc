# Missions 167-170 push note

Curated UTF-8 snapshot pushed 2027-01-01 at owner instruction to smart-meter-soc and private ai-analog-engineer-research, same tree both repos.
Production baseline unchanged, manifest enforcement off, production HOLD, BG x2 unchanged, 0 fully qualified.
Binaries/huge/raw files excluded below; mission ZIPs remain local in goal workspace for regeneration (verify SHA-256).
167: geometry DRC 29->0, LVS match, fill candidate DRC 45, CLK nb tie flagged. 168: Rail A frozen by owner, AFE on AVDD 3.3V, LDO to VREG25, LVS match.
169: CLK nb/pb disconnect mirror generator iref18 drawn, CLK/PGA tran+MC PASS, LVS match. 170: fill regenerated DRC 45, geometry/antenna 0, LVS match; die density + EM/IR multi-feed owed.

## Mission 167
- ZIP: AEIC-AUTONOMY167-2027-01-01.zip
- SHA-256: 436638e0836659ca344608a252b371790a868da3cdb74a4bfb1fe5ad4ad58514
- Staged: 132 files
- Excluded: 7 files
  - recovery/mission167_geometry_fill/analog167_routed.gds (6290066 B, binary)
  - recovery/mission167_geometry_fill/drc167f.lyrdb (182774 B, binary)
  - recovery/mission167_geometry_fill/lvs167routed.lvsdb (4338807 B, binary)
  - recovery/mission167_geometry_fill/analog167_fill.gds (13260178 B, binary)
  - recovery/mission167_geometry_fill/drc167fill3b.lyrdb (156964 B, binary)
  - recovery/mission167_geometry_fill/lvs167fill.lvsdb (11350508 B, binary)
  - recovery/mission167_geometry_fill/analog167_fill.png (2654542 B, binary)

## Mission 168
- ZIP: AEIC-AUTONOMY168-2027-01-01.zip
- SHA-256: af63c4620761aec9fcfd2024a50b33a0a5e6db9b5d2d0ca3ec7ba8e7d6744d98
- Staged: 13 files
- Excluded: 4 files
  - recovery/mission168_rail_a/analog168_routed.gds (6290424 B, binary)
  - recovery/mission168_rail_a/drc168routed.lyrdb (182774 B, binary)
  - recovery/mission168_rail_a/lvs168routed.lvsdb (4339023 B, binary)
  - recovery/mission168_rail_a/analog168_routed_nofill.png (905085 B, binary)

## Mission 169
- ZIP: AEIC-AUTONOMY169-2027-01-01.zip
- SHA-256: a35e89470d178cecb35b4033ffb9db3fd44f22fbf404a0c4803806e54b8ef276
- Staged: 170 files
- Excluded: 4 files
  - recovery/mission169_clk_bias/lvs169routed.lvsdb (4351729 B, binary)
  - recovery/mission169_clk_bias/drc169routed.lyrdb (182774 B, binary)
  - recovery/mission169_clk_bias/analog169_routed.gds (6304184 B, binary)
  - recovery/mission169_clk_bias/analog169_routed_nofill.png (907069 B, binary)

## Mission 170
- ZIP: AEIC-AUTONOMY170-2027-01-01.zip
- SHA-256: cf790505cb61e5529cc64f11b4b8de56b749e55e8dabba6d19be66fe7e8db42e
- Staged: 14 files
- Excluded: 4 files
  - recovery/mission170_fill_signoff/analog170_fill.gds (13267832 B, binary)
  - recovery/mission170_fill_signoff/drc170fill.lyrdb (156964 B, binary)
  - recovery/mission170_fill_signoff/lvs170fill.lvsdb (11356763 B, binary)
  - recovery/mission170_fill_signoff/analog170_fill.png (2657921 B, binary)
