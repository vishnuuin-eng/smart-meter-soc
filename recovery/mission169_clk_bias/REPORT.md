# Mission169 — CLK nb/pb disconnect ECO (mirror generator, iref18)

Date: 2027-01-01. Owner: "CLK nb/pb disconnect ECO".
Candidate only — production HOLD, 0 blocks fully qualified,
staged local, not pushed. No BG change, no fill regeneration.
[M] measured, [E] estimate, [U] unmeasured.

## Plain verdict

**CLK nb/pb are disconnected from NB_CASCN/PB_BIAS and fed by a
drawn mirror generator at iref18. Deep LVS netlists match,
ports 136 = 136, DRC 117 density-only (geometry 0, antenna 0)
— identical class counts to Mission168. Polygon shorts 0.
CLK/PGA tran + MC PASS. Rail A preserved (AFE on AVDD 3.3 V,
LDO out = VREG25).**

## 1. ECO drawn (eco169.py on Mission168 GDS)

- Cut CLK nb/pb M4 stubs at x1426-1428 (nb y347.11-347.49,
  pb y348.71-349.09). East segments stay on global
  NB_CASCN/PB_BIAS (dead stubs, still connected to globals).
- Generator in empty south strip x1044-1125, y315.3-327.0
  (between LDO top 311.7 and CLK bottom 330.1):
  - pfet 6 fingers W5/L2 (W30 total), NWELL + ntap to AVDD,
    gate PB_BIAS, drain CLK_NB.
  - nfet 6 fingers W5.215/L6 (W31.29 total), ptap to AVSS,
    gate PB_FOLD, drain CLK_PB.
  - Shared S/D diffusion, alternating source/drain M1 bars,
    M2 source/drain rails, gate bars north.
- Routes: CLK_NB M3 east y316.2-316.6 + M3 north x1411.1 with
  M4 jog over PHI1 M3 shield (y329.6), tap CLK internal M4
  nb route at (1411.1,347.3). CLK_PB M4 east y318.2-318.6 +
  M3 north x1413.1, same jog, tap pb route at (1413.1,348.9).
  PB_BIAS M4 west to trunk x1034.6; PB_FOLD M4 west + south
  riser x1037.4 + M3 jog to PB_FOLD trunk top (1034,228.8);
  AVDD M5 east y319.8-320.4 to AVDD trunk; AVSS M4 west +
  M3 jog to AVSS shield trunk x1032.7.
- Schematic: XCLK nb->CLK_NB, pb->CLK_PB;
  Mclknb_src CLK_NB PB_BIAS AVDD AVDD pfet_03v3 w=30u l=2u;
  Mclkpb_sink CLK_PB PB_FOLD AVSS AVSS nfet_03v3 w=31.29u l=6u.
- Two shorts caught and fixed during ECO (measured, retained):
  CLK_NB M3 route crossed CLK_PB M3 via pad (LVS merged
  CLK nb=pb) — NB route shifted south; PB M3 stub crossed
  NB M3 route — PB east route moved to M4.
- **Deep LVS: netlists match** [M], extracted pfet W30/L2,
  nfet W31.29/L6, gates PB_BIAS/PB_FOLD, CLK nb/pb on
  separate internal nets, ports 136 = 136, no merged labels.
- **DRC 117** = DCF.1a 109 + DCF.1b/PL.8/M1.4-M5.4/MT.3 x8,
  geometry 0, antenna 0 — same as Mission168 [M].
  First draw was 181 (plus-enclosure/offgrid/via/spacing);
  all new geometry cleared, no density change.
- Polygon short check 0 multi-net, via-box overlaps [] [M].
- Fill candidate NOT regenerated (regenerate next slice;
  generator zone needs fill keepout review).

## 2. Electrical verification (sim169/, ngspice GF180)

CLK tran tt27/ss105/ff-40 (CLK134, Mission139 lumped caps):
- Ideal iref18 anchor reproduces Mission139 exactly
  (divB rise 55.32/60.29/50.99 ns) [M].
- Mirror vs ideal: every tap/edge within 0.35 ns;
  divB rise 55.02/60.05/50.64, fall 57.78/63.24/53.72 ns;
  non-overlap both-high 0.0 ns all pairs/corners;
  chbr 0-1.648..1.656 V, divB full 0-3.3 V [M].
- Mirror bias i_nb 18.09-18.15 uA, i_pb 18.09-18.22 uA
  (freeze 18+-1 uA PASS); nb ripple <=1.5 mVpp,
  pb 35-43 mVpp intrinsic class [M]. CLK+mirror
  Idd ~48-51 uA [E].
- Old global tie measured for contrast: nb diode
  10.28-10.62 uA, pb diode 2.52-2.57 uA, divB fall
  337.85-342.20 ns (~6x mirror) — disconnect justified
  on timing alone [M].

PGA tran globB + mirror gate-only load:
- tt27 gain +0.758% asym 0.019%; ss105 gain +0.980%
  asym 0.055% (Mission167 globB anchors +0.762/0.040,
  +0.997/0.048); mirror delta <=0.02 pp, PB_BIAS/PB_FOLD
  unchanged to 0.1 mV [M].

MC (mismatch=1):
- Mirror DC ss105 n=32: i_nb 18.091+-0.076,
  i_pb 18.093+-0.047 uA; tt27 n=16 similar; all in band [M].
- PGA globB+mirror ss105 n=16: gain +1.063+-0.030%
  (max +1.123%), asym 0.106+-0.017% (max 0.134%),
  i_nb 18.060+-0.064, i_pb 18.462+-0.067 uA [M].

Flag retained: PB_FOLD reference is 11.75 uA/diode in PGA
deck vs 11.5 uA BIAS fixture, so in-deck i_pb nominal
18.51-18.55 uA — still inside 18+-1 freeze band; exact-18.1
width would be ~30.6u vs drawn 31.29u [E]. Freeze reference
definition before any resize; drawn device passes all above.

## Honest limits / next steps

1. LVS match vs assumed mapping still (VDAC=VREF, VCM=BG
   vbuf, CLK v16 source open).
2. Lumped-cap sims only, no signoff PEX; CLK 9-corner/
   supply/en=0/startup/jitter owed; PGA MC deck Vdd 3.0 V
   seed-paired, no globB-only MC control.
3. Unpowered-LDO leakage/backfeed sim still owed.
4. Next: fill regeneration + signoff, unpowered-LDO sim,
   or push 167-169 only on owner instruction.

## Deliverables
- analog169_routed.gds + analog169_routed_nofill.png
- eco169.py, analog169_augmented.spice, extracted169routed.cir
- drc169routed/lvs169routed logs+db, polygon_check169.py
- sim169/ (sim169.py, results json, REPORT.md, decks/logs)
- probe169.py
