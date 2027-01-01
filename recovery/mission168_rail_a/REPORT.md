# Mission168 — Rail A freeze implemented (AFE on AVDD 3.3 V)

Date: 2027-01-01. Owner: "Freeze Rail A: AFE on 3.3V".
Candidate only — production HOLD, 0 blocks fully qualified,
staged local, not pushed. No BG change, no fill regeneration.
[M] measured, [E] estimate, [U] unmeasured.

## Plain verdict

**Rail A is now physical in the routed assembly: PGA/INT1/INT2/
COMP x3 run on AVDD 3.3 V, LDO output is disconnected from the
AFE and brought out as new top port VREG25. Deep LVS netlists
match, ports 136 = 136, DRC 117 density-only (geometry 0,
antenna 0) — identical class counts to Mission167. Polygon
short check 0. BG-right floorplan kept. LDO kept drawn as a
depopulatable external-VREG option, default unpowered.
CLK bias freeze: own 18.0 uA reference, disconnect nb and pb
from NB_CASCN/PB_BIAS (ECO design below, not yet drawn).**

## 1. ECO implemented (eco168.py on Mission167 routed GDS)

Only the 12 AFE blocks were on AVDD_AFE (= LDO out); CLK/BIAS/
POR/BG/LDO-input already ran on AVDD 3.3 V [M, M167 spice].
Three shapes + one label changed, all at LDO east fanout:
- Cut LDO OUT M4 rail (y7.23-7.57) at x1416-1417.5.
- Strap AFE-side M4 rail to AVDD M4 rail (y4.0-4.4, gap was
  0.4 um) with M4 bar x1420-1421, y4.0-7.6.
- VREG25 port: M4 widening x1409.2-1410.8/y7.1-7.9 on LDO stub,
  via4 + M5 pad x1409-1411/y6.4-8.4, label VREG25.
- Label AVDD_AFE -> AVDD; schematic: AFE vdd pins AVDD_AFE->AVDD,
  XLDO out -> VREG25, header AVDD_AFE -> VREG25 (136 ports kept).
Rejected first attempt, measured: south-trunk bridge at x1200
shorted NB_CASCN|VCM (those south M5 trunks are bias/reference,
not supplies) — caught by LVS merged pin, removed. Final:
- **Deep LVS: netlists match**, extracted pins 136, no merged
  labels, XLDO out = VREG25 [M].
- **DRC 117** = DCF.1a 109 + DCF.1b/PL.8/M1.4-M5.4/MT.3 x8,
  geometry 0, antenna 0 — same as M167 routed [M]. (First
  VREG widening added M4.2a x1, shrunk, cleared.)
- Polygon short check 0 multi-net, via-box overlaps [] [M].
- Fill candidate NOT regenerated: M167 fill (DRC45) geometry is
  unchanged except this ECO corner; regenerate after CLK ECO.

## 2. Floorplan: keep BG-right, do not revert A134

| Item | Keep BG-right routed (adopted) | Revert A134 |
|---|---|---|
| State | DRC0-geometry/LVS-match/47-47/antenna0 assembly exists [M] | No routed GDS ever; placement accounting only [M M135/137] |
| Cost | This ECO only [M] | Full reroute; convergence took M143 31/47+84 shorts -> M167 DRC0/LVS over 8 missions [M]; weeks, reopens opens/shorts class [E] |
| Envelope | 2346x810=1.900mm2, spill density 45.3% [M M137] | 1.860mm2 (-2.2%), 44.5% [M M137] |
| VREF | far 1954um, crosses middle stack shielded; clk->VREF 25.1fF upper bound [M M135/158], signoff PEX owed [U] | far 1495um (-31%), no crossing [E M135] — revert's one real win, no measured failure to fix |
| CLK | Between COMP_N/BG, 35um gaps, shields/keepouts [M]; CLK->far PGA -40% [E] | Far east, quiet rule ok, distribution +1.02mm [E] |
| LDO heat | Rail A switches it off: ~0 unpowered, 1.74-1.79mW idle Iq, ~5.8mW at 5mA ext [E] | SE corner, but BG then 10um from LDO [M M135] |

Verdict: revert buys -31% VREF length for discarding the only
valid assembly. Keep; reopen only if signoff PEX/EM/IR fails.

## 3. LDO new job: external VREG option, default unpowered

LDO: out 2.493V, Iq 526-543uA, PSRRmin 31.07dB, noise
49.1uVrms, area 117,729um2, no enable pin [M M139/140/150].
- CLK+BIAS+POR quiet supply: load ~63uA tt27 [M M139] vs Iq
  8.5x load (~1.95mW vs 0.21mW [E]); BIAS outputs 3.3V-referenced
  (pb_bias to 2.43V, nb_cascn to 2.52V [M]) cannot run from
  2.493V; CLK swing drop re-imports switch-overdrive problem.
  **Reject.**
- BG supply: 257.5uA tt27 [M]; total ~2.6mW vs 0.85mW [E],
  full BG requal + LDO noise on BG supply, BG PSRR [U]. **Reject.**
- CLK v16 1.6V source: wrong voltage. **Reject**; v16 remains
  its own open item.
- **External VREG pad (adopted): keep drawn, default depopulated**
  (omit Rpre/Cpre/Cout on board). Tested DC 0.1/5/10mA, inrush
  56-64mA board limit [M]. Idle-powered burns ~37% of AFE power
  [E], so board-gating is mandatory, not optional. Unpowered
  state leakage/backfeed via VREF/PB/NB stubs + out pad [U] —
  sim before freeze; fallback disable-in-place stub disconnect.
- Remove entirely: frees 117,729um2 (8.2% drawn analog [E]) but
  partial reroute + DRC/LVS/fill redo. **Defer** to die-area hunt.

## 4. Pad map consequences (89 pads S23/W18/N25/E23 [M M143])

- 4 LDO south pads ldo_vin/cpre/vout/ldo_avss die x1412/1512/
  1612/1712: keep as planned for VREG option (vout pad = VREG25
  route at die integration; assembly port at core-local
  1410,7.4). Pad current/ESD at inrush unverified [U].
- If LDO later disabled/removed: spend slots on extra AVDD/AVSS
  pair (Rail A puts full ~1.45mA AFE [E] on AVDD/AVSS pads) or
  eFuse VPP/BG trim-test, not restoring east test pads.
- AVSS east interface x2448 core-local (die x2828): no pad
  [M M162]. Routed tree already returns west to ldo_avss region
  ~1.1mm [E]. **Accept return via ldo_avss** (keep it AVSS in
  all options), verify EM/IR/shield impedance [U]; add SE pad
  (89->90) only if that evidence fails. Jogging AVDD trunk
  alone solves nothing (no slot to land on).
- Sense-pad alignment / segment plan unchanged by Rail A [M].

## 5. CLK nb/pb disconnect + bias freeze (design, not drawn)

Problem [M M167]: CLK nb diode sinks 10.0-12.9uA from
NB_CASCN, Vnb -261..-424mV, ss105 PGA gain -1.479% (0.52pp
margin). New DC sims this mission (ngspice GF180, 5 corners,
AVDD 3.3V; clk_bias_run.py/results):
- CLK pb diode on PB_BIAS: sinks only 2.52-2.57uA (equivalent
  iref 2.55uA vs 18 intended, ~7x starved), shifts PB_BIAS
  +7.7..+11.3mV [M] — disconnect pb too, not just nb. True
  layout tie is worse than M167 globC2 measured [E].
- **Freeze CLK iref = 18.0 +-1uA per diode.** Evidence chain:
  093 chose 12.5uA over 10 (asym), 096 chose 15 (i10 asym
  0.559% FAIL), 111 chose 18 (asym 0.195/0.183%, fold MC
  16/16), all M150/167 PGA anchors run iref18 (PVT 9/9, MC
  16/16) [M]. M139 "iref18 incompatible" judged divB vs
  superseded 85ns tap intent; M139 itself measured overlap
  0.0ns at i18, no clock-internal gate broken [M]. Reverting
  to 12.5uA would break PGA anchors + force requal. Below
  15uA is falsified territory.
- Generator: mirror-set measured 18.09-18.22uA all 5 corners
  [M] — pfet 30/2 gate PB_BIAS into CLK nb, nfet ~31/6 gate
  PB_FOLD sinking CLK pb; gate-only load on globals, AVDD/
  AVSS referenced (Rail A consistent), area ~300-800um2 [E],
  static 36uA/119uW [E]. Resistor-set spreads 13.8-22.4uA PVT
  [M], rejected as primary.
- Conditions: Rail A (now frozen) + PB_BIAS/PB_FOLD per-diode
  current scaling frozen (42uA into 7 pb_bias diodes).
- ECO next slice: cut CLK nb/pb stubs, draw mirror pair in
  CLK east strip, PB_FOLD gate route, re-verify DRC/LVS/
  polygon/antenna; owed sims: CLK tran 9 corners vs M139 i18
  anchors, PGA tran globB+mirror clockgen, MC n=16, supply
  sweep, decap/jitter decision.

## Honest limits / next steps

1. LVS match vs assumed mapping still (VDAC=VREF, VCM=BG vbuf,
   CLK v16 source open); Rail A retired only AVDD_AFE assumption.
2. Unpowered-LDO leakage/backfeed sim owed before VREG freeze.
3. AVDD trunk IR/EM at ~1.45mA, VREF coupling signoff PEX,
   AVSS return impedance, fill regeneration: owed [U].
4. Next: CLK disconnect ECO (above), then fill + signoff;
   push 167-168 only on owner instruction.

## Deliverables
- analog168_routed.gds + analog168_routed_nofill.png
- eco168.py, analog168_augmented.spice, extracted168routed.cir
- drc168routed/lvs168routed logs+db, polygon_check168.py
- clk_bias_run.py + clk_bias_results.json, probe168.py
