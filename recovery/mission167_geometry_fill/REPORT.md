# Mission167 — Geometry cleanup + PGA nb_cascn recheck + density fill

Date: 2027-01-01. Owner: go ahead next steps. Sequence geometry36
cleanup preserving LVS/47 nets/antenna0, PGA nb_cascn electrical
recheck, cautious density-fill candidate + DRC/LVS. No closing, no
BG change, no push, no rail decision. Candidate only — production
HOLD, 0 blocks fully qualified, staged local, not pushed.

## Plain verdict

**Geometry DRC 29 -> 0. Deep LVS netlists match, 47/47 nets,
0 shorts polygon-verified, antenna 0, ports 136 = 136.**
(Mission166 "geometry/other 36" included 7 global-density items;
true geometry 29, broad density 117.) Density-fill candidate:
DRC 117 -> 45, all density-class (DCF.1a 39 + M1.4-M5.4/MT.3
die-global 6), LVS still match, antenna 0. **PGA nb_cascn global
tie is benign, but CLK nb tied to NB_CASCN is not acceptable
as-is** (below). Not DRC-clean, not a chip pass.

## 1. Geometry ECO (eco167.py, measured iterations)

DRC trajectory: 146 -> 140 -> 128 -> 119 -> 118 -> **117**
(density 117, geometry 0, antenna 0).
- V4.2a x3: deleted redundant stacked via4s (CHBR_B, CLK, PHI1).
- M4.3 x2: enlarged CLK_EN/CLK_M M4 via pads to min area.
- MT.4: south interface square extended south to min area.
- MT.1/M4.1 width necks x13: corner/notch fills aligning edges
  (INT1/INT2 CHI/CHV jogs, PHI2B bridge, via-pad widening,
  thin M4 bar thickened south, M4 bottom step cut at x954 with
  via4 recentred for enclosure).
- MT.2a x10: channel self-notch merge; BG south top-stubs shaved
  to BG pin edges (top cell only, BG cell untouched — this also
  cleared the 3 BG140_X2 cell-local markers, they were top-stub
  interaction); BIAS150 cell-local pair was two nets 0.1um apart
  — lower bar shaved 68.3->67.94 for 0.46 spacing. A first fill
  attempt there shorted AVSS|NB_CASCN, caught by LVS, reverted
  to the shave; final LVS match re-verified.
- Polygon short check PASS (0 multi-net, 0 via-box), LVS match.

## 2. PGA nb_cascn electrical recheck (pga_nb_cascn_recheck.md)

ngspice GF180, DC 5 corners + tran tt27/ss105/ff-40, Mission150
anchors reproduced. PGA150 nb_cascn already has a full generator
per channel (identical BIAS150); INT/LDO loads DC-open.
- Global generators only (3xPGA+BIAS, no CLK): Vnb +6..+9mV,
  ss105 gain +0.997%, asym 0.048%, ripple 21.9mVpp — PASS.
  Benefit: chop ripple on Vnb 28-32 -> ~6-9mVpp, Znb 91-138k
  -> 10-16k ohm LF.
- **CLK134 nb is a real DC load** (clockgen delay bias diode,
  intended iref 18uA): sinks 10.0-12.9uA, pulls Vnb down
  261-424mV. True tie incl. chop-delay shift: gain -0.674%
  tt27 / -1.479% ss105 (anchors 107 -0.505..+0.601%, 150
  +0.184..+1.042%), asym 0.137/0.238%, ripple +25..36%.
  ss105 margin to +-2% gate only 0.52pp before MC.
- **Recommended fix (next slice, not done here): disconnect CLK
  nb from NB_CASCN, give CLK its own 18uA bias as designed;
  keep PGA/BIAS/INT/LDO global.** Resolve CLK pb vs PB_BIAS
  similarly. Sensitivities: PB_BIAS current scaling per
  paralleled diode undefined; rail B (2.493V) needs bias
  re-referencing, not just AFE requal.
- Limits: 3 tran corners, no MC/noise-fold/THD/startup;
  INT/LDO cascode shift under pulled-down Vnb unmeasured;
  lumped PEX, assembly parasitics unmodelled.

## 3. Density-fill candidate (fill167.py + fill167_pass3.py)

Assembly-level, top cell only, dummy datatype4 only, Mission141
cautious policy (metal 2.6/4.2, same-layer >=2.5, CLK zone 3.5,
adjacent >=0.5/1.0 zero overlap verified, FuseTop >=6, clock
labels 10um / sensitive 7um keepouts, COMP 4/6.8, POLY 6x6 on
DCOMP). Pass1 CAP_MK DCOMP keepout 3um: COMP 25.09%, DCF.1b +
PL.8 cleared, DCF.1a 144 fragmented. Pass2 CAP_MK keepout 0
(DCOMP only, no deck rule; coupling review owed): COMP 28.69%,
DCF.1a 63. Pass3 second offset DCOMP grid at deck-minimum
keepouts: **COMP 30.48%, POLY 15.49%, DCF.1a 39**.
- Final fill DRC **45** = DCF.1a 39 + M1.4/M2.4/M3.4/M4.4/M5.4/
  MT.3 (6, die-global >30% metal coverage; assembly metals
  M1 9.45/M2 7.37/M3 11.13/M4 20.79/M5 18.59% cannot close
  cautiously — balance must come from die-level fill outside
  analog/clock, rest-of-die must average ~32-35% per metal).
- No dummy-spacing violations, geometry 0, antenna 0,
  polygon 0 shorts, **deep LVS netlists match** on filled GDS.
- Tiles: DCOMP 19900+~2370, DPOLY 3520, DM1 11488, DM2 14424,
  DM3 18829, DM4 20736, DM5 17650. Adjacent overlap 0um2.
- East/north strip fill is candidate-only, regenerable at die
  integration. Fill coupling not PEX-measured (extraction blind
  to datatype4); dummy-aware signoff RC/EM/IR owed. DRM
  window/dummy-size rules not in open deck — no signoff claim.

## Honest limits / next steps

1. CLK nb disconnect + own bias (recommended above) — needs
   routing ECO + LVS/DRC re-verify; PB_BIAS scaling freeze.
2. DCF.1a 39 residual + die-level metal density audit/fill at
   full-chip integration; signoff RC/PEX, EM/IR owed.
3. Rail A/B, VDAC/VCM drive, CLK v16, AVSS x2448 pad: owner's.
4. LVS match vs assumed-mapping schematic only.
5. Staged local only; not pushed.

## Deliverables

- analog167_routed.gds (geometry-clean, DRC117 density-only)
- analog167_fill.gds (fill candidate, DRC45) + analog167_fill.png
- eco167.py, fill167.py, fill167_pass3.py, fill_plan.md,
  pga_nb_cascn_recheck.md + pga_nb167/, polygon_check167.py,
  render167.py, run_drc167.sh, run_lvs167.sh, probe167.py
- drc167f/drc167fill3b logs+lyrdb, lvs167routed/lvs167fill logs,
  extracted167routed/extracted167fill.cir, analog167_augmented.spice
