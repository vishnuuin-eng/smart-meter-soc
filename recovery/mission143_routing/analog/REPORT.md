# Mission143B — analog assembly top-level routing (partial, shorts retained)

2026-12-29/30. No push, production HOLD, AFE not closed, 0 fully qualified.
Worker was interrupted by service restart; this report was written from its
on-disk artifacts (route143.py/.log/.json, analog143_routed.gds 6.2 MB,
short_pairs.json, geometry143.json). DRC/LVS logs in this dir predate the
final GDS (17:15 vs 21:07) — **no DRC/LVS pass is claimed for this GDS**.

## What was routed [M from route143.json]
A* router on M4/M5 over real block GDS (BG140_X2, LDO140, PGA/INT1/INT2/
COMP134 x3, POR/BIAS/CLK134), B137 BG-right placement, envelope
2346x810 um core-local. 47 top-level nets attempted, total routed length
25,732 um: 31 nets with zero terminal fails (channel PGA->INT1->INT2->COMP
x3, PHI1/1B/2/2B/RST/RSTB, COMP_CLK1N/2, CHBR/CHBR_B, PB_TAIL/PB_FOLD/
PB_BIAS/NB_CASCN bias, VREF 4,522 um shielded, AVDD, POR_OUT, CLK_EN/M/V16,
COMP_I/N_OUTP).

## FAILs retained (not hidden)
- 16 nets with terminal fails: VCM, AVSS, AVDD_AFE (partial), COMP_V_OUTP/B,
  COMP_I/N_OUTB, PGA sense-pad escapes x6 (terminals south of grid),
  BO_VALID, POR_NT1, BG_VNOTCH_TP.
- **Shorts: 84 net pairs, 557 overlap cells** in the router's own geometry
  checker (short_pairs.json), worst AVSS-SHIELD 40, AVDD_AFE-PB_FOLD 38,
  AVSS-VREF 24, AVDD_AFE-AVSS 23. Via-landing/track-width spacing in the
  A* grid is the suspected class; root-cause + rip-up/reroute owed.
  This GDS is therefore a routing candidate, NOT a clean assembly.
- LDO->AFE rail (AVDD_AFE) incomplete and rail freeze still open
  (LDO 2.493 V vs AFE decks 3.3 V, Mission135/143C).
- No density fill (correct per Mission141: routing first, fill after).

## Files
analog143_routed.gds, analog143_routed_nofill.png (rendered from GDS,
4340x1890), route143.py/.log/.json, route143_aux.json, short_pairs.json,
geometry143.json, analog143_augmented.spice, render143.py.
Next: fix via/track spacing in router, reroute supply/shield nets first,
then DRC/LVS/connectivity on the final GDS, then PEX coupling recheck
(BG ripple must stay ~269 uVpp, Mission140).
