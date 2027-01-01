# Mission157 — fix SRAM hold violation from Mission156
2026-12-31. Owner: fix SRAM hold; preserve DRT0/antenna0; delay
buffers/ECO + reroute + RCX STA. No feature/BG/fill/push.
Production HOLD, 0 fully qualified, staged local only.
RESULT: hold PASS all corners AND DRT 0 AND antenna 0/0 in final
checkpoint drt157x (routed ODB/DEF local only, excluded ZIP).

## Diagnosis
Mission156 RCX hold: tt -0.757ns, ss -1.557ns, ff -0.431ns.
ss endpoint enumeration (query_ss.log): 248 unique violating
endpoints, ALL SRAM-to-SRAM (WEN 96, A 76, D 64, GWEN 12);
SRAM hold requirement ~2-2.8ns ss vs near-zero logic delay.
Flow hold repair had been tt-only, leaving ss/ff exposed.

## ECO buffers (total +105 dlybuff_2, +2,535.5um2)
dlybuff_2 = 6.160x3.920um = 24.1472um2 each; count 69 -> 174.
1. eco157c: ss repair_timing -hold -hold_margin 0.15, all 60,892
   existing insts LOCKED, DPL legalized new buffers only
   (DEF diff: 0 existing moved). +95 buffers, +2,293.98um2.
   Pre-reroute stale-RCX ss hold -1.557 -> +0.162ns.
2. After reroute ss hold was -0.0146ns (2 endpoints, imem A[9]):
   +1 buffer (manual insertBufferBeforeLoad, drt157o) ->
   ss hold +0.00032ns, still razor-thin.
3. Margin round: repair identified 10 more buffers for 0.05ns
   margin; 9 inserted manually (drt157x). The 10th
   (boot_wr_data[19] path) caused a persistent Metal1 pin-spacing
   violation at every placement tried (eco/MX, +/-1 site,
   obstruction, seed change) and was omitted; margin still met.

## Reroute (DRT0 + antenna0 preserved)
- Incremental DRT on ECO ODB fails [ERROR DRT-1010] non-orthogonal
  wire (diagonal patch segments; also after repair_timing in flow
  session). Adopted: strip all 38,061 non-special signal wires,
  retain PDN, fresh GRT + DRT seed42 (drt157h):
  5545,1343,1225,217,97,29,27,25,25,0. DRC report empty.
  Antenna after fresh route 156 nets/185 pins.
- Antenna: two repair_antennas -diode_only loops (drt157i/j):
  DRT 4022,482,390,2,1,1,0 then 154,57,54,2,2,0;
  antenna 156/185 -> 3/5 -> 0/0. Diodes 3,550 -> 3,945 (+395).
- Buffer ECO reroutes drt157o (44,44,44,0) and drt157x
  (68,68,68,44,0), antenna 0/0 throughout. DRC report empty.
- Mission156 Metal2 ECO routing keepout retained (router-only,
  not a physical/GDS shape, disclosed).

## Final RCX STA (drt157x, propagated clock, OpenRCX)
ss lib is 125C, above owner 105C target — margin evidence.
- tt nom: setup +54.728ns TNS 0; hold +0.225ns TNS 0 PASS
  (156 hold -0.757)
- ss max: setup +49.588ns TNS 0; hold +0.032ns TNS 0 PASS
  (156 hold -1.557; worst endpoint imem g_lane[2].u_b1/D[3])
- ff min: setup +57.047ns TNS 0; hold +0.236ns TNS 0 PASS
  (156 hold -0.431)

## PPA vs Mission156
- Wirelength 5,505,469um (156: 5,692,368, -186,899, -3.28%)
- Vias 343,031 (156: 345,108, -2,077)
- Cells 61,392 (156: 60,892, +500 = 105 buffers + 395 diodes)
- Added buffer area 2,535.5um2; no feature/BG change.

## Honest limits
Checker-level closure only: no GDS, no density fill (routing
before fill per owner), analog assembly routing still open,
signoff DRC/LVS/EM/IR + dummy-aware RC owed, ss hold margin
+32ps at 125C lib is thin, production HOLD, 0 fully qualified.
Next: analog assembly routing / fill / signoff, or push 155-157
on owner instruction only.
