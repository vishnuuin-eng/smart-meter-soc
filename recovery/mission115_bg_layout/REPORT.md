# Mission115 BG layout aggressive compaction
2026-12-28 GF180MCU 3.3V, production HOLD, NO push, staged local.
Verdict: **BG core heart compacted 441x362 -> 410x239um, area
159,746 -> 97,778um2 (-39% vs Mission114, -71% vs Mission113),
geometry DRC clean, fill DRC PASS 0, LVS PASS vs augmented as-laid,
Magic DRC 0; full BG NOT laid out** (startup/chop/caps/seed/clamp +
DAC/buffer/SC-notch still not drawn, same scope as 113/114 for
apples-to-apples). 0 fully qualified. Post-layout sim NOT rerun.
Drawing (no fills, actual GDS shapes): `bg115_core_nofill.svg/.png`.

## 1. Where Mission114 wasted area (owner: "still not compact")
1. Passive band 130um tall: PNP pitch 12um (cell is 8.28um), R2 single
   column 108um tall, NMIR/DEM/NCASC/STAIL channels stacked serially
   above the passive devices instead of nested beside them.
2. BIASP/BIASN own bands (39um) while SNC band had 86um empty each side.
3. Finger pitch L+2.6, group gap 6.6, bus/spine pitch 1.3, channel
   overhead 2.2+4.0um per band: all looser than DRC requires.
4. Spine reserved 40um for 26 tracks; row-to-spine gaps 5um each side.

## 2. Compaction applied (matching rules preserved)
- PNP pitch 12 -> 9.5um (57x47.5um ring, dummy ring + coincident
  centroids unchanged, asserted).
- R2 folded into 2 columns x 10 rows (114x54um vs 50x108): same unit
  segments 38.4um, same palindromic sequence split col1/col2; R2a/R2b
  2D centroids coincident at (0.5,4.5) grid units, asserted. Inter-
  column links: R2a on M4, R2b on M2 rerouted over the vdd ntap stub
  (found by LVS: direct M2 link shorted to ntap stub).
- NMIR/DEM nested beside PNP/R1 (left), NCASC beside R2 (right), each
  with own bus channel inside passive height; passive channels split
  L (PNP/R1) / R (R2). Passive band 130 -> 63um. Channel y's must be
  mutually disjoint (all buses span to spine): NMIR/NCASC and
  PASSIVE_L/R overlaps found by LVS as net shorts, respaced. Long
  stubs must not cross another group's via2 row (NCASC stub vs STAIL
  via2 short, found by LVS) -> STAIL moved into SPLOAD left empty.
- Bias rows packed into SNC band empties (BIASPL/NL left, BIASPR/NR
  right, shared SNC channel): two bands deleted, channel 6 -> 11 nets.
- Pitches: finger L+2.35, group gap 5.2, bus pitch 1.0, spine pitch
  1.0 (26 tracks = 26um), channel overhead 1.6+3.2um. All DRC-legal
  (zero geometry violations; one M3 spacing 0.25um found and fixed).
- Matched halves (SIN/SFD/SNC/PMIR) still mirrored about spine at same
  y; DEM branches grouped; split nwells per bulk group; SNC bulk=vss
  retained (DNWELL decision owed). Device sizes/fingers unchanged,
  LVS augmented netlist identical to Mission114 (76 devices).

## 3. PPA vs Mission114 [M]
| metric | 113 | 114 | 115 | delta vs 114 |
|---|---|---|---|---|
| core bbox | 481x713 | 441x362 | 410x239 um | |
| core area | 342,951 | 159,746 | 97,778 um2 | -39% |
| x2 bbox area | 700,156 | 326,740 | 197,943 um2 | -39% |
| passive band | - | 130um | 63um | -52% |
| COMP / POLY coverage | 8.8/5.7 | 19.6/13.1 | 31.6/21.5 % | |
| max 100um window COMP/POLY | 48/38 | 50/38 | 55/42 % | no max-density viol. (global max 70%) |
| PEX caps (Magic C, cthresh 0.1f) | 634 / 4,512fF | 495 / 2,204fF | 516 / 2,676fF | +21% cap |
Power unchanged schematic 257uA tt27 x2 [M112]; no post-layout power.
Trade: denser packing + tighter pitch raises PEX cap +21% vs 114
(still -41% vs 113); per-net in pex_caps.json (VSS 702, NB 262,
VDD 219, STT 204fF). Prior ~145k um2 total BG x2 estimate: drawn
core x2 alone is now 198k bbox incl. guard/spine; DAC/buffer/notch/
caps/startup still to add, integration sharing must be priced drawn.

## 4. Verification (separate verdicts)
- KLayout foundry DRC core: **13 violations, all density** (DCF.1a x7,
  M1.4, M2.4, M3.4, M4.4, M5.4, MT.3), zero geometry/via/antenna.
- Fill variant DRC: **PASS, 0 violations** (DM1 tile 3.5/4.5um to reach
  M1 >30% global; block-level only, die integration not qualified).
- Magic DRC: **0 errors**. LVS vs augmented as-laid (76 devices):
  **PASS "Netlists match"** (extracted R2a L460.8, R2b L153.6,
  PNP NE=1/8/1+20 dummy [M]).
- LVS vs full schematic: FAIL by omission + SNC bulk, retained.
- PEX (Magic, C only): 516 caps, 2,676fF [M]. No R extraction.
  Post-layout sim NOT_RUN; Mission113 collapse still confounded.

## 5. Remaining room / next
Remaining empties: SIN sides (~50um), SPLOAD right, PCASC right,
passive middle-top, above NCASC. Next levers, in order: (1) PCASC
channel track sharing L/R (15 nets is the tallest channel), (2) split
PCASC/PMIR subgroups into SIN/SPLOAD empties (matching risk, needs
thermal review), (3) draw startup+chop+caps into remaining empties,
then PEX sim + post-layout PVT/MC <=105C, (4) DAC/buffer/notch +
true x2 integration and re-price. SNC bulk decision still owed.
Rerun: see README_RERUN.md. Probe: python3 probe115.py
