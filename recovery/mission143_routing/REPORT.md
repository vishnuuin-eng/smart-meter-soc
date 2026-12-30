# Mission143 — complete all top-level routing (attempted; NOT complete)

2026-12-29/30. No push, production HOLD, AFE not closed, 0 fully qualified.
Owner instruction: "Completed all routings", routing before fill
(Mission141 correction). Three workstreams ran in parallel. Honest
verdict: **PDN fixed and interface mapped, but detailed routing did not
converge on either side — digital DRT stalls ~3.7k violations, analog
assembly GDS has 84 shorted net pairs. This is not a routed chip.**

## A. Digital + SRAM + pads PDN/DRT (digital/REPORT.md, drt_analysis.md)
- PDN obstruction-aware redo DONE [M]: analog/eFuse keepouts, SRAM channel
  straps + bridges (126 repair vias), AVDD/AVSS separated from core
  VDD/VSS. PSM entries VDD 300 / VSS 226, all pad-ring abstract; all
  12 SRAM + core supply pads in main grid; zero core shapes in analog.
  (Mission138 "3.53M violations" was a LibreLane counting artifact.)
- GRT congestion **0** (M138: 2), wirelength 4.524M um, 41,408 nets,
  antenna 198->0, density 0.560.
- DRT iter0 8,837 -> iter1 3,883 -> iter2 stalled 3,680 @60%, killed.
  94.9% Metal2 short/spacing, diffuse across north+east logic L — root
  cause is density arithmetic (0.560 everywhere, M2 pitch zero slack),
  not SRAM channels. More iterations extrapolate to ~3.2k, not zero.
  No routed DEF/GDS; latest DEF is post-GRT (14.4 MB, in run dir local).
- M4/M5 signal obstruction over analog rejected: GRT congestion 1097.
  Digital M4/M5 over analog envelope remains an assembly blocker.
- STA tt post-GRT setup+hold 0; ss/ff post-route owed.

## B. Analog assembly routing (analog/REPORT.md)
- A* M4/M5 routing over real block GDS, B137 BG-right, 47 nets,
  25,732 um, 31 nets terminal-clean (channels, clocks, bias, VREF).
- FAIL retained: 16 nets with terminal fails (sense-pad escapes,
  COMP outb, VCM/AVSS/AVDD_AFE partial, BO_VALID, POR_NT1) and
  **84 shorted net pairs / 557 overlap cells** (router geometry check).
  No DRC/LVS claim on final GDS. Worker interrupted by restart;
  artifacts preserved on disk.

## C. Pads/interface (interface/REPORT.md)
- Complete pin map: 89 pads preserved S23/W18/N25/E23; LDO Vin/Cpre/
  Vout/AVSS pads funded south-middle by muxing east test pads 8->3
  (east LDO pads rejected: ~2 mm trunk across BG). Sense pairs aligned
  under PGAs. Clock trunk route checked: zero crossings of quiet blocks.
- 48 interface nets mapped, 21 escape routes with coordinates.
  DEF-level plan only, no GDS/DRC/LVS claim.

## Blockers to "all routings complete" (next decisive steps)
1. Digital density relief: logic area audit/re-synthesis, spill areas,
   SRAM channel widening, or die 3.4 mm owner cost call (M137) — then DRT.
2. Analog router via/track spacing fix + rip-up/reroute supply/shield
   nets, DRC/LVS/connectivity, BG coupling PEX recheck.
3. Rail freeze (LDO 2.493 V feeds AFE?), VDAC/VCM missing block,
   BG bias feed + POR nt1 + CLK v16 sources, eFuse VPP pad.
4. Only after routing closes: density fill regeneration (M141 policy),
   signoff RC/EM/IR, post-route STA/DRC/LVS/PEX.

Staged local only, no push. Digital run dirs (3.6 GB) excluded from ZIP,
regenerable from digital/pnr/config143.yaml + pdn_cfg143.tcl.
