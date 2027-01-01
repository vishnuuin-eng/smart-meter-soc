# Mission162 — Owner freeze mapping/rails + LVS audit

2027-01-01. No BG change, no density fill, no push. Production HOLD,
0 fully qualified. Evidence-based freeze candidate; owner rail decision
NOT invented.

## Plain verdict
**LVS mismatch root cause found, and it is not only mapping:** Mission160
morphological closing 0.16 um bridged the 0.28 um stub fence and shorted
32 nets into one extracted mega-net (incl. AVDD+AVSS). The 160/161 GDS
connectivity and part of their DRC gain are therefore invalid; rect-level
checker used geometry JSON, not GDS polygons, so it missed it. Removing
closing leaves 2 real via-box shorts from Mission159 routing. Rail/mapping
freeze items below remain owner decisions; recommendation given, not taken.

## LVS classification (measured, controlled reruns)
1. **Closing short (dominant, Mission160/161):** build160.py closing0.16
   = sized(+0.16).sized(-0.16) bridges gaps <0.32 um; north/east stub
   fence gap is 0.28 um (0.66 pitch - 0.38 width). Extracted161: one net
   joins 32 labels AVDD|AVDD_AFE|AVSS|BO_VALID|CHBR|...|VCM; INT2/COMP
   all pins on it. Layer-isolation extraction: M4-only top shapes merge
   INT2 15 pins->4 nets, COMP 11->5; M5-only/M3-only clean. No-route and
   no-label controls confirm top M4 shapes, substrate SUB global is the
   AVSS net name, not a separate fault.
2. **Pre-existing via-box shorts (Mission159, survive no-closing rebuild):**
   extracted no-closing160 has exactly 2 merged nets:
   - `AVSS|PHI1B`: PHI1B stacked via3/via4 at (1015.4,737.6) sits on AVSS
     M4 route rect x1014.9-1015.9,y732.8-738.8.
   - `CLK_V16|PHI1|RST`: RST stacked via at (268.4,444.2) on PHI1 M4
     route x268.24-268.56,y401.6-488; CLK_V16 via at (1434.2,341.0) on
     RST M4 stub y340.71-341.09. Marginal: CHBR via overlaps NB_CASCN
     stub by 0.02 um (not extracted as short, still fix).
   Cause: router checked rect-rect overlap (0 found) but not via-box vs
   other-net rects on the intermediate layer.
3. **Top-port definition mismatch:** augmented schematic top = 131 ports,
   extracted top = 100 pins; 25 internal routed nets are labelled in
   layout but not schematic ports, 22 schematic ports (LDO gc/gp/gpre/ns/
   vpre/vsw, COMP nb x3, PGA chn/chp x12, PGA_V_INP_PAD) are unlabelled
   in layout. Fix by aligning port list to labelled interface nets and
   tying off/exposing internal LDO/PGA/COMP pins explicitly.
4. **Device topology:** MOS counts match per subcircuit; R/C differ by
   combine/aggregation. No wholesale missing block in extraction.
5. Labels: all 159 top labels on M5 metal; floating labels not the cause.
   Stub-vs-subcell-metal overlap only at intended pin trunks.

Fix path (next slice, not done here): rebuild assembly from Mission159
geometry + ECO rects with NO closing; move/repair the 3 via sites;
re-apply Mission161 exact notch fill only with spacing guard > fence gap
and GDS-polygon short check (not rect JSON); align top ports; rerun deep
LVS. DRC will regress toward 159/160-no-closing values until width-neck
fix is redone safely. Do not use 161 DRC 319 as connectivity-clean.

## Rail freeze candidate: LDO 2.493 V vs AFE 3.3 V (owner decides)
Facts: LDO out 2.493 V (decks il 5 mA, Cout 150 nF, inrush 58.9 mA);
all AFE decks ran 3.3 V; Int2 conditional on regulated 3.3 V; PGA CM
freeze <=1.70 V; parallel AFE ~4.77 mW tt at 3.3 V (~1.45 mA);
separate analog/digital supplies confirmed; B137 BG-right/LDO-near-AFE
only pays if LDO feeds AFE.
- Option A (AFE on AVDD 3.3 V, LDO pad/external only): zero AFE
  requalification; LDO purpose/pads (4 south pads) largely wasted;
  B137 placement benefit lost; AFE PSRR = board AVDD quality.
- Option B (AFE on LDO 2.493 V): headroom above CM max falls
  1.60 V -> 0.79 V; SC switch NMOS overdrive at VCM~1.22 V falls
  ~1.38 V -> ~0.58 V (Ron ~2.4x estimate, settling/charge-injection
  requal owed); Int2/PGA/COMP PVT+MC+noise+SNDR all requalify at
  2.493 V; LDO dissipation ~(3.3-2.493)*1.45mA = 1.17 mW + Iq, well
  inside 5 mA deck; PSRR benefit 31 dB class retained; clock swing/
  level interface to digital and COMP output levels shift down 0.807 V.
- Recommendation: **B only if owner accepts full AFE requalification
  slice; otherwise A and revisit LDO purpose.** No decision taken here.

## Mapping freeze table
| Item | Current assumption | Evidence | Freeze action |
|---|---|---|---|
| VDAC | = BG VREF 1.216 V | INT1/INT2 vdac is SC DAC switch node, ~uA-class charge load (2 pF x 819.2 kHz); no VDAC block drawn (M143 missing-block) | Owner: direct VREF vs buffered/scaled VDAC block; check BG load/noise |
| VCM | BG vbuf = VCM, COMP inn = VCM | vbuf drive/noise under SC load unproven; COMP vrefcm also tied VREF in routing (two references into COMP) | Owner: confirm vbuf=VCM source + drive; clarify COMP inn vs vrefcm |
| CLK v16 | north interface CLK_V16 | v16 is 1.6 V rail for chopper-clock output stage only (decks V16=1.6 DC fixture); no on-chip source drawn | Owner: source = divider/regulator from AVDD or LDO; not a digital clock |
| AVSS pad | east interface x2448 core-local | die x2828,y365: no pad in 89-pad map (south last x2612, east x2924); moved in M160 to avoid AVDD trunk | Owner: adopt SE pad (breaks 89 count/south order) or jog AVDD trunk and restore original AVSS point |
| PB/clock map | PB_TAIL/FOLD/BIAS, cmd/div/chbr mapping as routed | Consistent in augmented netlist; phase assignment TBD since M143 | Owner confirm before LVS port alignment |
| BG bias/POR nt1 | interface stubs | Source/termination undocumented; startup-overshoot net | Do not improvise; owner/design slice |

## Retained
Analog not closed, 0 fully qualified; 160/161 DRC numbers not
connectivity-clean; signoff RC/EM/IR, fill after routing, VDAC/VCM/v16
sources, rail freeze, pad-map adoption all owed. Missions 160-162 staged
local, not pushed.
