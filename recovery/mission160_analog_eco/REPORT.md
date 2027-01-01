# Mission 160 — Manual ECO last 3 terminals + DRC cleanup (from Mission 159)

Date: 2027-01-01. Scope (owner): manual ECO for the last 3 open terminals,
DRC cleanup with width/pitch rebalance, preserve 0 shorts, antenna, DRC/LVS/PEX
evidence. No BG change, no density fill, no push. Candidate only —
production HOLD, 0 blocks fully qualified, staged local.

## Plain verdict

**All 47/47 nets terminal-clean (was 45/47), 0 short pairs preserved,
DRC 1418 → 1179, antenna 35 → 0. Not DRC-clean, LVS still mismatches.**
This is a router/test result, not a chip pass; do not use as signoff geometry.

## Manual ECO (eco160.py, A* on Mission 159 geometry)

Obstacles: block bboxes + other-net top rects expanded by lw/2+clearance;
via-pad M4 landing (0.56 µm) clearance-checked at every layer transition
(first attempt shorted PB_TAIL at the CHI via pad — caught, fixed, rerun).

- `CHI_INT1_INT2`: INT1_I.out stub end (621.8,370.4) → INT2_I stubjog
  y=718.4 at x=664. M5 0.52 / M4 0.36 µm, clearances 0.46/0.32.
  0 shields removed (shield-gap editing not needed).
- `AVSS` LDO.vss: stub (1440.4,81.2) north in east channel → AVSS tree
  (1455.6,418.8), width 1.0 µm.
- `AVSS` east interface: original point (2379.8,−14.8) sits under the AVDD
  M5 south trunk (y −15.3..−14.3, x1433–2436) — a via there shorts AVDD.
  Interface point **relocated to (2448,−14.8)**, east of the trunk end,
  label moved; route west at y=−13.2 (0.6 µm gap to AVDD trunk) then north
  joining the LDO.vss ECO trunk. Pad-map must adopt x2448 or jog AVDD.
- ECO added 43 rects / 6 vias; exact rect checker: **0 short overlaps**;
  M4 via pads 844 added, 5 skipped (same 5 as Mission 159).

## Width/pitch rebalance attempts (full reroute, rejected)

- A: pitch 0.7, M3/M4 w0.36, M5 min 0.52, clear34 0.32, seed16000:
  pass-1 initial 7 fail terms (159: 3) — killed.
- B: pitch 0.6, M3/M4 w0.36, M5 min 0.52, clear34 0.30, seed16000:
  pass-1 initial 8 fail terms / 5 nets — killed.
Wider wires at these pitches lose more terminals than the ECO gains;
Mission 159 geometry + ECO + cleanup below is the retained candidate.

## DRC cleanup (morphological closing, build160.py)

Top-cell M3/M4/M5 shapes: Region.sized(+a).sized(−a), notch/gap fill.
Sweep: a=0.08 → 1243, a=0.12 → 1233, **a=0.16 → 1179 (adopted)**.
ECO alone (no closing) reproduced 159's 1418 exactly — ECO added no
violations. Final DRC (GF180 variant D, no fill):

| Rule | 159 | 160 | Note |
|---|---|---|---|
| MT.1 width | 404 | 400 | staircase-jog diagonal necks, closing does not fix |
| M4.1 width | 350 | 351 | 0.32 µm wires, jog necks <0.28 |
| M4.2a spacing | 277 | 186 | 170 inside block (pre-existing), 16 channel |
| DCF.1a/b density | 109 | 109 | expected, no fill by scope |
| M3.1 width | 126 | 104 | |
| MT.2a spacing | 87 | 14 | closing gain |
| ANT.16/6 antenna | 35 | **0** | closing merged perimeter/gate ratio |
| M3.2a spacing | 13 | 0 | |
| V4.2a/V4.3b/V3.4a | 7 | 7 | 5 skipped via pads |
| singles (M1.4…MT.4) | 10 | 8 | |
| **Total** | **1418** | **1179** | density 109, antenna 0, geometry 1070 |

Width classes (855) are the residual: jog-neck diagonal width ≈0.7× drawn
width, so M5 needs ~0.62 µm / M4 ~0.44 µm drawn (Mission 158 values, which
cost terminals) or bend corner-fill squares trading width for spacing.
Not attempted here; next lever if DRC geometry must fall further.

## LVS / coupling

- Deep LVS: **netlists don't match** — opens are closed, so residual is the
  assumed net mapping (VDAC=VREF, COMP inn=VCM, PB groupings, clock mapping,
  AVDD_AFE = LDO 2.493 V rail freeze unconfirmed, CLK v16 source owed) and/or
  top-port labelling. Not an LVS pass. `extracted160.cir` retained.
- BG coupling (same first-order estimator as 158/159, upper-bound exposure,
  no shield credit, not signoff PEX): clock→VREF **24.70 fF** min gap
  1.15 µm, clock→VCM **4.26 fF** min gap 2.24 µm — unchanged (ECO nets are
  not clocks). Mission 140 BG-internal 1.087 fF / 269.5 µVpp remains
  internal-only. Signoff RC extraction still owed; no ripple claim.

## Honest limits / next steps

1. DRC geometry 1070 remains, dominated by jog-neck width (855). Options:
   corner-fill ECO, or accept and close at top-level integration.
2. LVS mismatch stands until mapping/rail freezes resolve.
3. AVSS east interface relocation x2448 must enter the pad map, or AVDD
   south trunk jogs around the original point.
4. Density 109: fill only after routing closes (owner sequence), cautiously
   near analog/clock. Antenna now 0 at DRC-checker level.
5. Signoff RC/PEX, EM/IR, post-layout PVT/MC/noise remain owed.
6. Staged local only; not pushed (155–159 pushed at owner direction earlier).

## Deliverables

- `analog160_routed.gds` — 159 assembly + ECO + closing0.16 + via pads, no fill
- `analog160_routed_nofill.png` — no-fill drawing from actual GDS
- `analog160_augmented.spice`, `route160.json`, `geometry160.json`, `eco160.json`
- `eco160.py`, `build160.py`, `route160.py` (rebalance attempts A/B logs),
  `add_viapads160.py`, `render160.py`, `run_verify160.sh`,
  `classify_drc160.py`, `probe160.py`
- `drc160.log/.lyrdb`, `drc160_classified.txt`, `lvs160.log`, `extracted160.cir`,
  closing sweep logs `drc160_close*.log`, rebalance logs `route160_a_killed.log`,
  `route160_b.log`
- `probe160.py` asserts 47 nets, 47 clean, 0 short overlaps, no floating
  shields, deliverables present.
