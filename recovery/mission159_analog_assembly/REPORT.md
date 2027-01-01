# Mission 159 — Analog assembly routing: close Mission 158's 6 open nets

Date: 2027-01-01. Scope (owner): close the 6 open analog nets from Mission 158
with negotiated congestion / finer grid; preserve 0 shorts; connect or remove
AVSS shields (none floating); report DRC by class, LVS, BG coupling/PEX
evidence. No BG change, no density fill, no push, no feature change.
Candidate only — production HOLD, 0 blocks fully qualified, staged local.

## Plain verdict

**Improved, not closed: 45/47 nets terminal-clean (was 41/47), 0 short pairs
preserved, but 2 nets / 3 terminals remain open and assembly DRC got worse
(1418 vs 630).** This is a test/router result, not a chip pass. Do not use as
signoff geometry.

## Nets

| Metric | Mission 158 | Mission 159 |
|---|---|---|
| Terminal-clean nets | 41/47 | **45/47** |
| Fail nets / terminals | 6 / 10 | **2 / 3** |
| Short pairs (top-level rect overlap) | 0 | **0** |
| Total routed length | 61,580 µm | 59,743.2 µm |
| AVSS shields kept / floating | 27 / 4 floating | **19 / 0 floating** |
| Spacing pairs <0.5 µm (approx checker) | — | 65 |

Closed since 158: NB_CASCN, PHI1, CLK_V16, CHV_INT1_INT2 (4 of the 6).
Remaining open:

- `CHI_INT1_INT2`: terminal `INT2_I.vx1` at (679.4, 718.4) core-local µm —
  north fanout slot; soft route exists but crosses AVSS shield/route
  (protected), so it was rejected to preserve 0 shorts.
- `AVSS`: terminals `LDO.vss` (1440.2, 81.2) and east south interface point
  (2379.8, −14.8). All 19 kept shields are connected to AVSS metal
  (probe-verified, none floating); shorted/floating shield segments were
  removed during negotiation cleanup, not left in the GDS.

## Method (what changed vs 158)

- Finer grid: 0.6 µm pitch (was 0.8), aligning tracks in the 2.4 µm
  north/east fanout fence.
- Negotiated congestion: sequential hard routing, then failed nets
  soft-rerouted through other nets' geometry with penalties; conflicting
  non-protected nets ripped up and hard-rerouted; best snapshot kept.
  VREF/VCM/AVSS/AVDD/AVDD_AFE protected (soft paths crossing them rejected).
- Flexible terminal tapping: pin terminal = whole escape stub, candidate tap
  points sampled along stub centrelines (fixes a 158 bug where A* could start
  on M4/M3 at an M5 stub without a via).
- Per-layer widths: signal/clock/bias/interface 0.32 µm on M3/M4 (min 0.28),
  full width on MetalTop/M5; sensitive/supply full width everywhere.
  Clearances M3/M4 0.28, M5 0.46 µm.
- Seeding: clock/signal westmost pin, bias from LDO terminal, supply eastmost
  pin, sense-pad interface nets from interface point.
- Interface points may shift up to ±24 µm along their channel; the label
  moves with the chosen point (recorded per net in route159.json
  `pt_choices`). No connector rect is drawn (an earlier connector version
  created 4 short pairs and was rejected).
- Best run: randomized order seed 16000, 3 passes, history penalty off,
  corridor restriction off, A* cap 1.2M expansions
  (`SEED159=16000 PASSES159=3 HIST159=0 PITCH159=0.6 HW159=2
  CAP159=1200000 CORR159=0`).
- Other attempts retained in logs: deterministic order 44/47 (4 fail terms:
  CLK_V16, POR_OUT, AVSS×2); AVSS-routed-early 44/47 with AVSS fully
  connected but PHI2/AVDD/PHI2B fenced open — AVSS trunk placement trades
  directly against clock/supply access.
- M4 via pads: 838 added, 5 skipped where a pad would short a neighbour.

Blocks/floorplan unchanged from 158: BG140 x2 (no BG change), PGA150/LDO150/
BIAS150, INT1/INT2/COMP/POR/CLK134, B137 BG-right placements, envelope
2346×810 µm core-local (die offset +380,+380). Assumed net mapping retained
from 143/158 and disclosed there (VDAC=VREF, COMP inn=VCM, PB_TAIL/PB_FOLD/
PB_BIAS/NB_CASCN groupings, clock mapping, AVDD_AFE = LDO 2.493 V output —
rail freeze still unconfirmed, AFE decks ran 3.3 V; CLK v16 source
confirmation still owed).

## DRC (GF180 variant D, assembly GDS, no fill)

**1418 violations — NOT clean, worse than 158's 630.** The finer pitch and
0.32 µm M3/M4 wires bought terminal closure at the cost of width/spacing
violations at jogs/necks. By class: density 109 (expected, no fill by
scope), antenna 35, geometry/other 1274.

| Rule | Count | Inside block | Channel |
|---|---|---|---|
| MT.1 min MetalTop width 0.44 | 404 | 0 | 404 |
| M4.1 min M4 width 0.28 | 350 | 0 | 350 |
| M4.2a min M4 spacing 0.28 | 277 | 170 | 107 |
| M3.1 min M3 width 0.28 | 126 | 0 | 126 |
| DCF.1a density | 108 | 102 | 6 |
| MT.2a min MetalTop spacing 0.46 | 87 | 7 | 80 |
| ANT.16/ANT.6 antenna | 35 | 22 | 13 |
| M3.2a min M3 spacing 0.28 | 13 | 0 | 13 |
| V4.2a / V4.3b / MT.4 | 3 each | 0 | 3 each |
| V3.4a, DCF.1b, PL.8, M1.4, M2.4, M3.4, M4.4, M5.4, MT.3 | 1 each | — | — |

Full classification: `drc159_classified.txt`; raw report `drc159.lyrdb`.

## LVS

Deep LVS (GF180, 5LM, mim B, top-level pins): **netlists don't match** —
consistent with the 3 open terminals and the assumed net mapping. Not an LVS
pass. Extracted netlist `extracted159.cir` retained.

## BG coupling (first-order geometry estimate, not signoff PEX)

Clock-net metal to sensitive nets, same estimator as 158 (overcounts
crossings, does not credit shields — upper-bound exposure, not ripple):

- Clock → VREF: **24.70 fF**, min same-layer gap 1.15 µm (158: 25.1 fF, 1.6 µm)
- Clock → VCM: **4.26 fF**, min gap 2.24 µm (158: 9.7 fF, 2.52 µm)

Mission 140 BG-internal evidence (1.087 fF, 269.5 µVpp ripple, lumped-cap
PEX) is unchanged and internal-only. Signoff RC extraction of the assembly
remains owed; no ripple claim is made from this estimate.

## Honest limits / next steps

1. 2 nets / 3 terminals still open (CHI_INT1_INT2, AVSS×2). Options:
   (a) manual ECO routing for the 3 terminals with shield-gap editing;
   (b) AVSS trunk-first with protected clock/AVDD corridors reserved;
   (c) accept candidate and close at top-level integration with digital.
2. DRC geometry violations (1274) need a width/spacing cleanup pass —
   pitch/width tradeoff must be rebalanced (e.g. 0.7 µm pitch, wider M4,
   jog/neck repair) before this geometry is usable.
3. Antenna 35: diode insertion owed. Density 109: fill only after routing
   closes, cautiously near analog/clock (owner sequence).
4. LVS mismatch stands until opens + assumed mapping are resolved
   (rail freeze, VDAC/VCM source, CLK v16 source).
5. Signoff RC/PEX, EM/IR, post-layout PVT/MC/noise remain owed.
6. Staged local only; Missions 155–159 not pushed.

## Deliverables

- `analog159_routed.gds` — assembly GDS with top-level routing + via pads, no fill
- `analog159_routed_nofill.png` — no-fill drawing from actual GDS
- `analog159_augmented.spice` — augmented top netlist (131 top ports)
- `route159.json` / `geometry159.json` — per-net results, pt shifts, rects/vias
- `route159.py`, `add_viapads159.py`, `render159.py`, `run_verify159.sh`,
  `classify_drc159.py`, `probe159.py` — rerun/verify scripts
- `route159.log`, `route159_3pass.log`, `route159_avssearly.log`,
  `drc159.log`, `drc159.lyrdb`, `drc159_classified.txt`, `lvs159.log`,
  `extracted159.cir`
- `probe159.py` asserts 47 nets, clean-count consistency, 0 short overlaps,
  no floating shields, deliverables present.
