# Mission171 child B — analog170 interface + PDN feed design

Date: 2027-01-01. Candidate only — production HOLD, 0 fully qualified,
no push, GDS not modified. BG x2 unchanged. Rail A (AFE on AVDD 3.3 V,
LDO out = VREG25 depopulated default) as Mission168–170.
[M] measured from GDS/files, [E] estimate with stated assumptions,
[U] unmeasured/owed. Machine-readable twin: `analog_interface.json`
(all 136 ports with every label instance, density, PDN model).

## Plain verdict

**The assembly is placeable at core offset (380,380) µm, but its
electrical interface is not pad-aligned and its supply trunks are not
signoff-able as drawn.** Block envelope is exactly 2346.1×810 µm [M],
yet routing stubs extend the GDS bbox to 2448.5×860.8 µm [M]: south
stubs intrude 11.6 µm into the pad ring, north stubs fill the 40 µm
interface channel, east AVSS stub sits at die x2828.5 with no pad.
Of 136 ports, only 9 (3 supply + 6 sense) go to pads; 91 are
digital-interface (56 BG trim + 25 BG ctrl/clock + 10 data/control),
26 internal-only, and 10 have no source at all (CLK_V16, POR_NT1,
8 BG bias feeds). A south-fence + east/north ring strap pair
(M4 8 µm + M5 5 µm south, M5/M4 8 µm north/east) fed from the single
avdd pad and two avss pads brings modelled loop IR from ~65 mV
(existing 1 µm trunks, pad-fed) to ~3 mV [E], J ≤0.25 mA/µm avg —
but riser/internal 1 µm distribution then dominates and must be
tapped at ≥5 points per rail. LDO vsw/vpre are internal-only in the
drawn LDO150 [M]: the ldo_vin/ldo_cpre pads have nothing to connect
to, so the VREG25 option needs an ECO before it can ever be powered.

## 1. Geometry, placement, ports [M]

- Top cell ANALOG170F, dbu 0.001 µm, 17 block instances
  (PGA/INT1/INT2/COMP ×3, LDO150, CLK134, BIAS150, POR134, BG140_X2).
- GDS bbox: x 0…2448.5, y −15.6…845.22 µm = 2.108 mm².
  Block envelope: x 0…2346.1 (INT2_V west edge to BG east edge),
  y 0…810.0 (PGA/LDO/BG south to BG north) = 2346.1×810 = 1.900 mm²,
  confirming the Mission137 B137 envelope. The extra bbox is stub
  fence: south y −15.6…0, north y 810…845.2, east x 2346…2448.5
  (AVSS stub + BG_VNOTCH_TP at (2420,96.2)).
- Placement assumption: assembly origin at core SW, offset
  **(380,380) µm die** (Mission137 core-local definition; also the
  offset used by the Mission171 merge). Then envelope die
  [380,380]–[2726.1,1190], bbox die [380,364.4]–[2828.5,1225.2],
  core [380,380]–[2920,2920], die 3300×3300.
  Consequences: (a) south stubs overlap the top 11.6 µm of south pad
  cells (pads y 26…376 die) — they are escapes, not keepout-clean;
  (b) north stubs (die y 1190…1225) occupy the planned 40 µm
  interface channel (core-local y 810…850) — digital M2/M3 keepout
  and SRAM south-row escape must use the bbox, not the envelope;
  (c) east slack core edge − bbox = 91.5 µm; east channel
  core-local x 2346…2540 (194 µm) is otherwise empty (circuit metal
  0% all layers, dummy ~1–2% [M]) and is the cleanest strap corridor.
  Shifting the assembly north to clear pads pushes north stubs into
  the SRAM row; no offset clears both — trim/connect stubs instead.
- Ports: 160 top-level label instances, **136 unique**, all on
  layer 81/10 (M5 label), exactly matching the
  `analog170_augmented.spice` ANALOG170F port list [M].
  Edge histogram of label instances: south (y<0) 61, north (y>810)
  54, east 1, internal 44. Full table in Appendix / JSON.

| Class | Count | Nets |
|---|---|---|
| Supply (to pads) | 3 | AVDD (4 labels), AVSS (3), VREG25 (1) |
| Sense inputs (to pads) | 6 | PGA_{V,I,N}_{VIN,INP}_PAD |
| Digital interface | 10 | COMP_{V,I,N}_OUT{P,B} ×6, CLK_EN, CLK_M, POR_OUT, BO_VALID |
| Digital BG trim | 56 | BG_{s,sb}[A,B]0–7 (32, south fence), BG_{t,tb}[A,B]0–5 (24, north) |
| Digital BG ctrl/clock | 25 | BG_bch/bchb, ckq/ckqb/ckqh/ckqhb ×6, cks/cksb/cksh/ckshb ×8 (south), ph1–3, sch/schb, st/stb A/B ×4 (north) |
| Internal-only | 26 | CH{V,I,N}_{PGA_INT1,INT1_INT2,INT2_COMP} ×9, PHI1/1B/2/2B, CHBR/CHBR_B, COMP_CLK1N/2, RST/RSTB, NB_CASCN, PB_BIAS/PB_FOLD/PB_TAIL, VREF, VCM, BG_VNOTCH_TP |
| Missing source | 10 | CLK_V16, POR_NT1, BG_ibp/ibn/icp1/icn2 ×{A,B} |

Internal-only means: already routed inside the assembly; the label
is a stub-fence/test artefact. **Do not connect them at integration**
— in particular VREF (1963.4,−9) and VCM (1961.6,−9) south stubs
must terminate with keepout, not escape to pads or digital. Same
for NB_CASCN/PB_* at (1146.2, 458.6…503.0) and PHI/RST/CHBR/
COMP_CLK at x 1432…1454 (CLK east edge).

### Pad alignment (Mission143 89-pad map, die µm) [M coords, E route]

Assembly south labels are **not** at pad pitch; every south net
needs fanout in the fence/pad-top corridor:

| Net | Assembly label (local → die) | Pad (die) | Δx |
|---|---|---|---|
| AVSS | (78.2,−14.8) → (458,365) | avss 512 | −54 |
| PGA_V pair | (73.7/75.8,−14.8) → (454/456,365) | v_sense_p/n 612/712 | −158/−256 |
| AVDD | (164,−14.8) → (544,365) | avdd 812 | −268 |
| PGA_I pair | (416.6/448.4,−14.8) → (797/828,365) | i_sense_p/n 912/1012 | −115/−184 |
| PGA_N pair | (749/753.2,−14.8) → (1129/1133,365) | in_sense_p/n 1112/1212 | +17/−79 |
| VREG25 | (1410,7.4) → (1790,387) | ldo_vout 1612 | +178 |
| AVSS (2nd) | shield trunk x1440 → die 1820 | ldo_avss 1712 | +108 |
| AVDD/AVSS east | (2436.2/2448,−14.8) → (2816/2828,365) | **none** | — |
| AVDD north | (1468.4,822.2) → (1848,1202) | none (digital-side tap) | — |

Sense pairs arrive 2–32 µm apart and must fan to 100 µm pad pitch
crossing the AVDD/AVSS distribution (cross on M4 under an AVSS
shield strap, pair together, guard both sides [E]). Which of
VIN/INP is p vs n is still undocumented [U, Mission143 flag].
BG south fence (trim s/sb x 1691…1706 and 2104…2119 at 0.92 µm
pitch, ctrl/clock x 1945…1979, all y=−9) must escape east along the
south corridor then north in the east channel to digital — it cannot
go south to pads (ldo/digital pads below) and must not cross BG
interior. North fence (trim t/tb, ib/ic, ph, st, sch at y=817.8;
COMP_OUT/CLK_EN/CLK_M/CLK_V16/POR_OUT/BO_VALID at y=845) escapes
directly north/east to digital logic.

## 2. Supply trunks as drawn [M geometry, E electrical]

Long trunk rects (Mission163 geometry, still valid post-168/169
except AVDD_AFE→AVDD strap at x1420–1421 and VREG25 pad):

- AVDD south: M3 x187–1434, y−14.1…−13.1, w1.0 (1246 µm);
  M5 x1434–2436, y−15.3…−14.3, w1.0 (1003 µm).
- AFE AVDD (ex-AVDD_AFE): M3 x1031–1430, y−3.9…−2.9, w1.0;
  north rails y737–752 w1.0, mid rails y342–344 w1.0,
  channel risers w1.0 (x344/605/686/1013, L≈140–160 µm).
- AVDD riser to CLK/BIAS/POR/BG: M4 x1428.9–1429.9, y28–325, w1.0;
  BG west riser M4 x1460–1464, y347–813, w1.0 (segmented).
- AVSS south: M5 x1440–2438, y−13.7…−12.7, w1.0 (998 µm) + east
  stub to x2448.5; west M5 x148–277, y−11.1…−10.1, w1.0;
  shield trunks M4 x1029–1033 (w0.6 pair, y0–460), north rails
  y751–758 w1.0/0.6 shields.
- Feed points available at assembly edge: AVDD south x164 and
  x2436.2, north x1468.4, mid x1428.2 (y26); AVSS south x78.2 and
  x2448, shield x1442 (y693.8). Only west/mid points are near pads
  (avdd die 812 = local 432; avss 512 = local 132; ldo_avss 1712 =
  local 1332). East/north points are strap taps, not pad feeds.

Currents [E, Mission170]: total ≈1.78 mA = AFE 1.45 (0.483/ch) +
BG 0.257 + CLK ~0.05 + BIAS/POR ~0.02; LDO depopulated = 0
(populated Iq 0.53 mA + external load is a separate VREG25 budget,
see §3). Assumed sheet R: M5 0.03, M3/M4 0.08 Ω/sq [E, audit170];
assumed EM class: M5 1.0, M3/M4 0.5 mA/µm width [E — foundry
sheet-R/EM table owed, U]. SC peak/transient current unmeasured;
J checked at 3× average as a placeholder [E/U].

Lumped tap model (loads at x164/500/840 = channels, 1250 = mid,
1900 = BG; AVDD fed at pad x432, AVSS at pads x132+1332; existing
1 µm trunk in parallel ignored for strap options — conservative):

| Distribution | AVDD worst drop | AVSS worst rise | Worst loop |
|---|---|---|---|
| Existing 1 µm M3 trunk | 53.2 mV @BG | 17.8 mV @N ch | **64.8 mV** |
| + M5 strap 5 µm | 4.0 mV | 1.3 mV | 4.9 mV |
| + south stack M4 8 µm + M5 5 µm | 2.5 mV | 0.8 mV | **3.0 mV** |
| + ring pair M5 8 µm + M4 8 µm | 1.8 mV | 0.6 mV | 2.2 mV |

(Mission170's 177 mV was the single-end-fed bound; pad-fed at
x432 it is 53 mV — still 5× over a 10 mV loop budget.)
J: existing trunk 1.78 mA/µm single-fed, ~0.9 mA/µm pad-fed west
segment — over assumed M3 class. Strap options: max segment
current ≈1.30 mA east of avdd pad → J = 0.26 mA/µm on 5 µm M5,
0.16 on 8 µm; at 3× transient 0.78/0.49 — inside assumed M5 class,
marginal on M4-only segments, hence stacked pair.

### PDN design (to draw at integration, not drawn here)

1. **South distribution pair** in the stub-fence band
   (local y −17…−9): AVDD M4 8 µm stacked under/with existing
   M3/M5 trunk, AVSS M5 5 µm widening the existing south trunk
   southward (clear of BG fence stub ends at y=−9.3). Crossings of
   sense/BG-trim M5 stubs happen on M4 underneath; keep an AVSS
   shield layer between AVDD strap and sense pairs; VREF/VCM stub
   ends (y≥−9.3) stay ≥5 µm from strap metal [E]. Pad-cell
   top-metal obstruction for the y<−16 sliver (die y<364, over pad
   cells) must be checked against pad LEF [U]; fallback is
   notching around sense stub ends at y −16…−8.
2. **East riser pair** in east channel x2346…2540: AVDD/AVSS
   M5+M4 12 µm each, AVSS inboard (shield toward BG, ≥20 µm from
   BG east edge x2346 [E]), tapping east stubs x2436/2448 and
   carrying BG south-fence escape bundle (trim+ctrl) on M3/M4
   outboard of the pair. DC-only straps beside BG; no clock/digital
   switching in this channel except the static trim bundle.
3. **North pair** in interface channel y810…850: AVDD/AVSS
   M5/M4 8 µm each + AVSS shield (≈24 µm of 40 µm), tapping AVDD
   north x1468 and feeding COMP/north rails; keep ≥10 µm from
   COMP_OUT/CLK north stubs, cross them on M4 only. This closes
   the ring: south pair + east riser + north pair, so BG and COMP
   are fed from two sides and no 1 µm segment carries >~0.5 mA.
4. **Taps**: via-stitched (array every ≤50 µm [E]) into existing
   trunks at x≈164, 432 (avdd pad), 840, 1030 (mid gap AVSS
   shields), 1428/1440 (mid), 1900 (BG south), 2436/2448 (east),
   1468 (north). Channel risers (1 µm, L≈150 µm, R≈12 Ω [E]) then
   carry ≤0.24 mA each (south+north feed) → ≤2.9 mV; BG internal
   distribution from east+north taps ≤0.13 mA/path [E]. Residual
   budget: strap loop ~3 mV + riser ~3 mV + internal [U] < 10 mV
   with margin for sheet-R error. Widening risers in place is the
   fallback if extracted IR fails.
5. **Pads**: 1× avdd + 2× avss is electrically enough at 1.78 mA
   [E] but is a single-point AVDD feed with no domain ESD clamp
   designed [U]. Recommend reserving one extra south slot
   (row ends x2612, SE slack) for avdd2, or repurposing ldo_vin
   only if VREG option is permanently dropped — owner call, breaks
   either 89-pad count or VREG option. Do not feed AVDD from
   dvdd/vdd pads (separate supplies, owner-confirmed).
6. **Decap**: board decap at avdd/avss pads assumed; on-chip decap
   in east channel / above-middle void (y585…810, x1037…1430,
   circuit metal ≤1% [M]) between strap pair — MOS-cap value/area
   unmeasured [U], MIM at 2 fF/µm² is too area-hungry for >50 pF.
   Supply-noise/PSRR with strap impedance + decap: sim owed [U].
7. Quiet rules: no strap over BG interior or VREF/VCM routes
   (VREF south route y−2…−1.2 x1461…2120, north rails y755…766);
   straps stay in fence/east/north corridors; clock north stubs
   cross straps on M4 with AVSS shield, never parallel-run >50 µm
   adjacent to AVDD strap [E].

## 3. Interface net list to digital/pads, with gaps

| Group | Destination | Status / gap |
|---|---|---|
| AVDD/AVSS | avdd/avss/ldo_avss pads + strap ring (§2) | PLAN; 1 AVDD pad, ESD clamp owed |
| VREG25 | ldo_vout pad (1612) | **GAP**: LDO150 vsw/vpre internal-only [M] — ldo_vin/ldo_cpre pads connect to nothing as drawn; VREG option needs ECO bringing vsw/vpre out (or tying vsw=AVDD and deleting Rpre/Cpre plan). Depopulated default unaffected. Unpowered leakage sim still owed [U] |
| Sense ×6 | south sense pads, fanout §1 | PLAN; p/n assignment undocumented [U] |
| COMP_OUT ×6 | digital metrology (north escape) | PLAN; outp vs outb selection + level/isolation when AVDD off [U] |
| CLK_EN/CLK_M | digital clock control (north) | PLAN; en=0 safe state, m function freeze owed |
| POR_OUT/BO_VALID | digital bias_valid FSM (north) | PLAN; async kill path |
| BG trim ×56 | digital shadow regs (s/sb via south→east channel; t/tb north) | PLAN; boot load from eFuse, AVDD-off isolation, default state before trim load [U] |
| BG ctrl/clock ×25 | digital/CLK (south fence via east channel; ph/sch/st north) | PLAN; source of ck*/ph* sequencing (digital vs CLK134) undefined [U] |
| VDAC | INT1/INT2 vdac = VREF assumed in routing | **ASSUMED mapping**: no VDAC block; BG VREF drive under SC charge load + noise unproven [U] |
| VCM | BG vbuf = VCM, COMP inn = VCM, COMP vrefcm = VREF | **ASSUMED mapping**: vbuf drive/noise unproven; two references into COMP to clarify [U] |
| CLK_V16 | (1434.2,341) + north stub (1188.2,845) | **MISSING SOURCE**: 1.6 V rail, no generator drawn; divider/regulator from AVDD is a design slice, not a route |
| POR_NT1 | (1434.2,571.4) + north stub | **MISSING SOURCE**: no nt1 pin on BG140_X2 [M] |
| BG_ib/ic ×8 | north fence y817.8 | **MISSING SOURCE/termination**: startup-overshoot root-cause net — do not improvise tie-off |
| BG_VNOTCH_TP | east (2420,96.2) | Test point only; keepout, no pad in 89 map |
| eFuse VPP, trim-test | — | No pads reserved [U, Mission143] |

## 4. Density for die balance [M]

Coverage incl. dummy (datatype 4), recomputed from GDS; matches
audit170 over bbox. Assembly bbox 2.108 mm² of 10.89 mm² die.

| Layer | Circuit % | Dummy % | Total % (bbox) | Total % (envelope) | Deck min | Rest-of-die avg needed (audit170) |
|---|---|---|---|---|---|---|
| COMP | 13.60 | 16.89 | 30.49 | 31.12 | 25 | 23.7% |
| POLY | 9.49 | 6.00 | 15.50 | 15.94 | 14 | 13.6% |
| M1 | 5.77 | 3.69 | 9.46 | 10.34 | 30 | 34.9% |
| M2 | 2.74 | 4.62 | 7.36 | 8.01 | 30 | 35.4% |
| M3 | 5.10 | 6.03 | 11.13 | 11.87 | 30 | 34.5% |
| M4 | 14.15 | 6.65 | 20.80 | 22.69 | 30 | 32.2% |
| M5 | 12.94 | 5.65 | 18.60 | 19.97 | 30 | 32.7% |

Metal density closure depends on aggressive fill outside
analog/clock + routed digital/SRAM [E]; the §2 strap ring adds
~0.04–0.05 mm² per layer M4/M5 in fence/east/north corridors [E],
negligible for
density but it consumes the corridors fill would otherwise use —
regenerate fill after strap routing, keep dummy keepouts over
VREF/VCM/clock/BG as Mission170. DCF.1a 39 + 6 die-global density
DRC remain open (Mission170).

## Honest blockers / next steps

1. PDN strap ring is a sized design [E], not drawn/routed; pad-cell
   obstruction, extracted IR/EM with foundry sheet-R/EM table, and
   supply-noise sim are owed [U]. Do not sign off EM/IR on stubs.
2. VREG25 cannot be powered as drawn (vsw/vpre internal) — ECO or
   formally drop ldo_vin/cpre pads to AVDD/AVSS duty (owner call).
3. VDAC/VCM assumed mapping, CLK_V16 source, POR_NT1 source,
   BG ib/ic termination: four design decisions, not routing.
4. BG trim/ctrl south-fence escape (48 lines) + sense fanout +
   strap crossings need a real south-corridor route with coupling
   check vs sense/VREF; nothing here is routed GDS.
5. Digital obstruction must expand envelope→bbox; north stubs vs
   SRAM south-row escape and M4/M5-over-analog rules recheck [U].
6. Level/isolation design for all 91 digital-interface nets when
   AVDD is off / during POR: not designed [U].

## Appendix — all 136 ports (local µm, layer 81/10; die = local + (380,380))

| Net | Class | Layer | Label coords (x,y) |
|---|---|---|---|
| AVDD | supply | 81/10 (M5 label) | (164.0,-14.8); (2436.2,-14.8); (1428.2,26.0); (1468.4,822.2) |
| AVSS | supply | 81/10 (M5 label) | (78.2,-14.8); (2448.0,-14.8); (1442.0,693.8) |
| BG_VNOTCH_TP | internal_only | 81/10 (M5 label) | (1953.2,-9.0); (2420.0,96.2) |
| BG_bch | digital_interface_bg_ctrl | 81/10 (M5 label) | (1945.2,-9.0) |
| BG_bchb | digital_interface_bg_ctrl | 81/10 (M5 label) | (1948.4,-9.0) |
| BG_ckq1 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1969.8,-9.0) |
| BG_ckq2 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1971.6,-9.0) |
| BG_ckqb1 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1973.4,-9.0) |
| BG_ckqb2 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1975.3,-9.0) |
| BG_ckqh | digital_interface_bg_ctrl | 81/10 (M5 label) | (1977.1,-9.0) |
| BG_ckqhb | digital_interface_bg_ctrl | 81/10 (M5 label) | (1979.0,-9.0) |
| BG_cks1 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1966.1,-9.0) |
| BG_cks2 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1978.0,-9.0) |
| BG_cks3 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1976.2,-9.0) |
| BG_cksb1 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1974.3,-9.0) |
| BG_cksb2 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1972.5,-9.0) |
| BG_cksb3 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1970.7,-9.0) |
| BG_cksh | digital_interface_bg_ctrl | 81/10 (M5 label) | (1967.0,-9.0) |
| BG_ckshb | digital_interface_bg_ctrl | 81/10 (M5 label) | (1968.8,-9.0) |
| BG_ibnA | missing_source_gap | 81/10 (M5 label) | (1679.1,817.8) |
| BG_ibnB | missing_source_gap | 81/10 (M5 label) | (2132.0,817.8) |
| BG_ibpA | missing_source_gap | 81/10 (M5 label) | (1686.1,817.8) |
| BG_ibpB | missing_source_gap | 81/10 (M5 label) | (2125.0,817.8) |
| BG_icn2A | missing_source_gap | 81/10 (M5 label) | (1680.1,817.8) |
| BG_icn2B | missing_source_gap | 81/10 (M5 label) | (2131.0,817.8) |
| BG_icp1A | missing_source_gap | 81/10 (M5 label) | (1687.1,817.8) |
| BG_icp1B | missing_source_gap | 81/10 (M5 label) | (2124.0,817.8) |
| BG_ph1 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1884.6,817.8) |
| BG_ph2 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1887.6,817.8) |
| BG_ph3 | digital_interface_bg_ctrl | 81/10 (M5 label) | (1890.6,817.8) |
| BG_sA0 | digital_interface_bg_trim | 81/10 (M5 label) | (1691.7,-9.0) |
| BG_sA1 | digital_interface_bg_trim | 81/10 (M5 label) | (1692.6,-9.0) |
| BG_sA2 | digital_interface_bg_trim | 81/10 (M5 label) | (1693.5,-9.0) |
| BG_sA3 | digital_interface_bg_trim | 81/10 (M5 label) | (1695.4,-9.0) |
| BG_sA4 | digital_interface_bg_trim | 81/10 (M5 label) | (1696.3,-9.0) |
| BG_sA5 | digital_interface_bg_trim | 81/10 (M5 label) | (1697.2,-9.0) |
| BG_sA6 | digital_interface_bg_trim | 81/10 (M5 label) | (1698.2,-9.0) |
| BG_sA7 | digital_interface_bg_trim | 81/10 (M5 label) | (1699.1,-9.0) |
| BG_sB0 | digital_interface_bg_trim | 81/10 (M5 label) | (2119.4,-9.0) |
| BG_sB1 | digital_interface_bg_trim | 81/10 (M5 label) | (2118.5,-9.0) |
| BG_sB2 | digital_interface_bg_trim | 81/10 (M5 label) | (2117.6,-9.0) |
| BG_sB3 | digital_interface_bg_trim | 81/10 (M5 label) | (2115.8,-9.0) |
| BG_sB4 | digital_interface_bg_trim | 81/10 (M5 label) | (2114.8,-9.0) |
| BG_sB5 | digital_interface_bg_trim | 81/10 (M5 label) | (2113.9,-9.0) |
| BG_sB6 | digital_interface_bg_trim | 81/10 (M5 label) | (2113.0,-9.0) |
| BG_sB7 | digital_interface_bg_trim | 81/10 (M5 label) | (2112.1,-9.0) |
| BG_sbA0 | digital_interface_bg_trim | 81/10 (M5 label) | (1700.0,-9.0) |
| BG_sbA1 | digital_interface_bg_trim | 81/10 (M5 label) | (1700.9,-9.0) |
| BG_sbA2 | digital_interface_bg_trim | 81/10 (M5 label) | (1701.8,-9.0) |
| BG_sbA3 | digital_interface_bg_trim | 81/10 (M5 label) | (1702.8,-9.0) |
| BG_sbA4 | digital_interface_bg_trim | 81/10 (M5 label) | (1703.7,-9.0) |
| BG_sbA5 | digital_interface_bg_trim | 81/10 (M5 label) | (1704.6,-9.0) |
| BG_sbA6 | digital_interface_bg_trim | 81/10 (M5 label) | (1705.5,-9.0) |
| BG_sbA7 | digital_interface_bg_trim | 81/10 (M5 label) | (1706.4,-9.0) |
| BG_sbB0 | digital_interface_bg_trim | 81/10 (M5 label) | (2111.2,-9.0) |
| BG_sbB1 | digital_interface_bg_trim | 81/10 (M5 label) | (2110.2,-9.0) |
| BG_sbB2 | digital_interface_bg_trim | 81/10 (M5 label) | (2109.3,-9.0) |
| BG_sbB3 | digital_interface_bg_trim | 81/10 (M5 label) | (2108.4,-9.0) |
| BG_sbB4 | digital_interface_bg_trim | 81/10 (M5 label) | (2107.5,-9.0) |
| BG_sbB5 | digital_interface_bg_trim | 81/10 (M5 label) | (2106.6,-9.0) |
| BG_sbB6 | digital_interface_bg_trim | 81/10 (M5 label) | (2105.6,-9.0) |
| BG_sbB7 | digital_interface_bg_trim | 81/10 (M5 label) | (2104.7,-9.0) |
| BG_sch | digital_interface_bg_ctrl | 81/10 (M5 label) | (1893.6,817.8) |
| BG_schb | digital_interface_bg_ctrl | 81/10 (M5 label) | (1896.6,817.8) |
| BG_stA | digital_interface_bg_ctrl | 81/10 (M5 label) | (1614.3,817.8) |
| BG_stB | digital_interface_bg_ctrl | 81/10 (M5 label) | (2196.8,817.8) |
| BG_stbA | digital_interface_bg_ctrl | 81/10 (M5 label) | (1615.5,817.8) |
| BG_stbB | digital_interface_bg_ctrl | 81/10 (M5 label) | (2195.7,817.8) |
| BG_tA0 | digital_interface_bg_trim | 81/10 (M5 label) | (1763.2,817.8) |
| BG_tA1 | digital_interface_bg_trim | 81/10 (M5 label) | (1764.2,817.8) |
| BG_tA2 | digital_interface_bg_trim | 81/10 (M5 label) | (1765.2,817.8) |
| BG_tA3 | digital_interface_bg_trim | 81/10 (M5 label) | (1766.2,817.8) |
| BG_tA4 | digital_interface_bg_trim | 81/10 (M5 label) | (1767.2,817.8) |
| BG_tA5 | digital_interface_bg_trim | 81/10 (M5 label) | (1768.2,817.8) |
| BG_tB0 | digital_interface_bg_trim | 81/10 (M5 label) | (2047.9,817.8) |
| BG_tB1 | digital_interface_bg_trim | 81/10 (M5 label) | (2046.9,817.8) |
| BG_tB2 | digital_interface_bg_trim | 81/10 (M5 label) | (2045.9,817.8) |
| BG_tB3 | digital_interface_bg_trim | 81/10 (M5 label) | (2044.9,817.8) |
| BG_tB4 | digital_interface_bg_trim | 81/10 (M5 label) | (2043.9,817.8) |
| BG_tB5 | digital_interface_bg_trim | 81/10 (M5 label) | (2042.9,817.8) |
| BG_tbA0 | digital_interface_bg_trim | 81/10 (M5 label) | (1769.2,817.8) |
| BG_tbA1 | digital_interface_bg_trim | 81/10 (M5 label) | (1770.2,817.8) |
| BG_tbA2 | digital_interface_bg_trim | 81/10 (M5 label) | (1771.2,817.8) |
| BG_tbA3 | digital_interface_bg_trim | 81/10 (M5 label) | (1772.2,817.8) |
| BG_tbA4 | digital_interface_bg_trim | 81/10 (M5 label) | (1773.2,817.8) |
| BG_tbA5 | digital_interface_bg_trim | 81/10 (M5 label) | (1774.2,817.8) |
| BG_tbB0 | digital_interface_bg_trim | 81/10 (M5 label) | (2041.9,817.8) |
| BG_tbB1 | digital_interface_bg_trim | 81/10 (M5 label) | (2040.9,817.8) |
| BG_tbB2 | digital_interface_bg_trim | 81/10 (M5 label) | (2039.9,817.8) |
| BG_tbB3 | digital_interface_bg_trim | 81/10 (M5 label) | (2038.9,817.8) |
| BG_tbB4 | digital_interface_bg_trim | 81/10 (M5 label) | (2037.9,817.8) |
| BG_tbB5 | digital_interface_bg_trim | 81/10 (M5 label) | (2036.9,817.8) |
| BO_VALID | digital_interface | 81/10 (M5 label) | (1434.2,568.4); (1305.8,845.0) |
| CHBR | internal_only | 81/10 (M5 label) | (1436.0,347.0) |
| CHBR_B | internal_only | 81/10 (M5 label) | (1432.4,335.0) |
| CHI_INT1_INT2 | internal_only | 81/10 (M5 label) | (621.8,370.4) |
| CHI_INT2_COMP | internal_only | 81/10 (M5 label) | (686.6,725.6) |
| CHI_PGA_INT1 | internal_only | 81/10 (M5 label) | (615.2,182.6) |
| CHN_INT1_INT2 | internal_only | 81/10 (M5 label) | (958.4,370.4) |
| CHN_INT2_COMP | internal_only | 81/10 (M5 label) | (1023.2,725.6) |
| CHN_PGA_INT1 | internal_only | 81/10 (M5 label) | (951.8,182.6) |
| CHV_INT1_INT2 | internal_only | 81/10 (M5 label) | (283.6,370.4) |
| CHV_INT2_COMP | internal_only | 81/10 (M5 label) | (349.4,725.6) |
| CHV_PGA_INT1 | internal_only | 81/10 (M5 label) | (278.6,182.6) |
| CLK_EN | digital_interface | 81/10 (M5 label) | (1450.4,395.0); (1124.0,845.0) |
| CLK_M | digital_interface | 81/10 (M5 label) | (1448.6,389.0); (1155.8,845.0) |
| CLK_V16 | missing_source_gap | 81/10 (M5 label) | (1434.2,341.0); (1188.2,845.0) |
| COMP_CLK1N | internal_only | 81/10 (M5 label) | (1437.8,353.0) |
| COMP_CLK2 | internal_only | 81/10 (M5 label) | (1441.4,365.0) |
| COMP_I_OUTB | digital_interface | 81/10 (M5 label) | (729.8,768.8); (597.8,845.0) |
| COMP_I_OUTP | digital_interface | 81/10 (M5 label) | (725.0,764.0); (573.8,845.0) |
| COMP_N_OUTB | digital_interface | 81/10 (M5 label) | (1066.4,768.8); (934.4,845.0) |
| COMP_N_OUTP | digital_interface | 81/10 (M5 label) | (1061.6,764.0); (910.4,845.0) |
| COMP_V_OUTB | digital_interface | 81/10 (M5 label) | (392.6,768.8); (261.2,845.0) |
| COMP_V_OUTP | digital_interface | 81/10 (M5 label) | (387.8,764.0); (237.2,845.0) |
| NB_CASCN | internal_only | 81/10 (M5 label) | (1146.2,458.6) |
| PB_BIAS | internal_only | 81/10 (M5 label) | (1146.2,471.8) |
| PB_FOLD | internal_only | 81/10 (M5 label) | (1146.2,487.4) |
| PB_TAIL | internal_only | 81/10 (M5 label) | (1146.2,503.0) |
| PGA_I_INP_PAD | sense_input | 81/10 (M5 label) | (416.6,-14.8); (615.2,135.2) |
| PGA_I_VIN_PAD | sense_input | 81/10 (M5 label) | (448.4,-14.8); (615.2,299.6) |
| PGA_N_INP_PAD | sense_input | 81/10 (M5 label) | (753.2,-14.8); (951.8,135.2) |
| PGA_N_VIN_PAD | sense_input | 81/10 (M5 label) | (749.0,-14.8); (951.8,299.6) |
| PGA_V_INP_PAD | sense_input | 81/10 (M5 label) | (73.7,-14.8); (277.6,135.2) |
| PGA_V_VIN_PAD | sense_input | 81/10 (M5 label) | (75.8,-14.8); (278.6,299.6) |
| PHI1 | internal_only | 81/10 (M5 label) | (1452.2,401.0) |
| PHI1B | internal_only | 81/10 (M5 label) | (1454.0,407.0) |
| PHI2 | internal_only | 81/10 (M5 label) | (1445.0,377.0) |
| PHI2B | internal_only | 81/10 (M5 label) | (1439.6,359.0) |
| POR_NT1 | missing_source_gap | 81/10 (M5 label) | (1434.2,571.4); (1338.2,845.0) |
| POR_OUT | digital_interface | 81/10 (M5 label) | (1434.2,574.4); (1274.0,845.0) |
| RST | internal_only | 81/10 (M5 label) | (1443.2,371.0) |
| RSTB | internal_only | 81/10 (M5 label) | (1446.8,383.0) |
| VCM | internal_only | 81/10 (M5 label) | (1961.6,-9.0) |
| VREF | internal_only | 81/10 (M5 label) | (1963.4,-9.0) |
| VREG25 | supply | 81/10 (M5 label) | (1410.0,7.4) |