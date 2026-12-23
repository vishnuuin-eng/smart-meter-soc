# AUTONOMY014 physical/system — CONDITIONAL_PASS (scope), product FAILs retained
Production NOT approved. Sprint12 active/18, Sprint13 not started, SMIC180 MVP unchanged. No push.
- Geometry: fresh ws_cascode_2row regen, Magic DRC 0 hier+flat, netgen LVS match uniquely (46 dev, 3559.8um2); foundry TOOL_BLOCKED.
- AFE ledger: clamp+PGA-WL2 booked, headline 428.967k um2, C usable -8.217k FAIL, C+290 reserve +1.683k arithmetic only, no fit claim.
- Blockers 12 parents open / 0 retired (BLOCKER_REGISTER.json). CPA UNKNOWN (template only).
- Cross-repo contract v2 executable (contract_v2.py) + doc; v1 abstains.
- validate.py + tests; results.json recomputed. Reserved gates unchanged.
Next: owner keepout decision; bandgap/comparator/OTA pilot cells; prospective CPA run; KLayout owner gate.
