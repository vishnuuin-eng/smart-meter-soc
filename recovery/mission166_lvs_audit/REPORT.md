# Mission166 — Internal-pin tie-off + island/LVS audit (from Mission165)

Date: 2027-01-01. Owner scope: classify/tie internal pins, aggregation,
diode extraction. Preserve 47/47 nets, polygon 0 shorts, antenna 0,
DRC 148 no worsen. No closing, no BG change, no density fill, no
push, no rail decision. Candidate only — production HOLD, 0 blocks
fully qualified, staged local, not pushed.

## Plain verdict

**Deep LVS: netlists match. DRC 148 -> 146 (density 110 expected
pre-fill, antenna 0, geometry 36), 47/47 nets, 0 shorts
(GDS-polygon verified), ports 136 = 136, unnamed top nets 18 -> 0.**
Layout matches the assumed-mapping schematic; rail/mapping decisions
(VDAC=VREF, VCM=BG vbuf, AVDD_AFE 2.493 V, CLK v16, AVSS x2448 pad)
remain owner's — LVS match does not validate those assumptions.
Not DRC-clean, not a chip pass.

## Island audit (root cause, extraction-driven)

Mission165 extracted top instances had 18 unnamed $ nets. Classified
by intended pin (audit166.py): every one was a real open island, not
an internal pin — stubjog gaps (0.02-0.30 um in geometry rects,
~0.48 um in actual GDS after Mission164/165 shrink/cuts) and missing
terminal via4s. 47/47 "terminal-clean" had counted stub terminals,
not electrical connection to block pins.

- VREF $62: BG vout island; south via stack at x1690.4 had no M4
  pad (skipped in 163, VCM jog occupies it). Stack moved east to
  x1690.79 with M4 pad + M5 extension, dangling vias deleted.
  (M3 bridge falsified first: west M3 segment is VCM, would short.)
- RSTB $87 (INT1/INT2 rstb), NB_CASCN $65 (CLK+LDO), LDO vdd,
  INT2_V/COMP_V north fanout (nb/pb_tail/phi1b/phi2b/vdd, COMP_V
  clk1n/clk2/vdd), CLK_EN/CLK_M/PHI2B interface: stubjog gap bridges.
- INT1 phi2/phi2b x3, INT2 phi2/phi2b x3, CHV vx1, BIAS vdd,
  POR vdd, LDO vdd: missing terminal via4 (+M4 pad) where M5 stub
  crosses block M4 pin trunk.
- Bridges are 0.44 um tall (trunk height) with overlap; first
  0.6 um-tall version measured DRC 163 and was rejected/redrawn.

## Internal pins / schematic alignment (make_spice166.py)

Schematic subckts were over-pinned vs layout labels. Internalised
(no device/net renamed): BG115_CORE 44->21 pins, DAC_CONST 54->19,
DAC_PTAT 38->17, LDO150 13->7 (gc/gp/gpre/ns/vpre/vsw),
PGA150 chn/chn_b/chp/chp_b, COMP134 nb. Added PGA150 nb_cascn:
layout ties PGA cascode bias to global NB_CASCN (schematic had it
internal RC only) — electrical re-check of PGA bias/noise owed.
All other cells pin-exact. Top ports unchanged 136.

## Diode extraction

Mission164 antenna diodes did not extract: no diode_mk (115/5) and
no LVPWELL (P terminal = lvpwell_con). Added marker + LVPWELL +
ptap anode tie to AVSS (CHBR_B: tap bar + M1 strap to PGA ptap
strip; RSTB: tap bar + M1 strap + via stack to AVSS stubjog).
Extracted: D AVSS CHBR_B / AVSS RSTB diode_nd2ps_03v3 A=9P P=12U,
matching schematic Dant lines. Antenna remains 0.

## Aggregation

Device counts schematic -> extracted: M 684->683 (one parallel MOS
combined in AUX), R 162->59, C 75->53, D 6->6, Q 4->4, X 26->26.
Series/parallel unit R/C combine (combine=true); no missing device
class. Deep LVS compare passes with aggregation.

## Final DRC 146

| Rule | 165 | 166 | Note |
|---|---|---|---|
| DCF density | 110 | 110 | expected, no fill by scope |
| MT.2a | 11 | 10 | 7 inside-block, 3 channel |
| MT.1/M4.1 width | 4/6 | 7/6 | bridge jog necks +3 |
| antenna | 0 | **0** | preserved |
| via/singles | 15 | 13 | VREF stack repair -2 |
| **Total** | **148** | **146** | density 110, antenna 0, geometry 36 |

## Honest limits / next steps

1. LVS match is vs assumed mapping/rail schematic (above). Rail
   A (3.3 V) vs B (LDO 2.493 V + requal) still owner's; VDAC/VCM
   drive, CLK v16 source, AVSS x2448 pad still owed.
2. PGA nb_cascn global tie: bias/noise/PVT re-check owed.
3. DRC 146: density fill after routing; geometry 36 (MT.2a 10,
   width 13, via/singles 13).
4. Diode ptap straps are new M1 routes; latchup/ESD review owed.
5. Signoff RC/PEX, EM/IR, post-layout PVT/MC/noise owed.
6. Staged local only; not pushed (160-166 unpushed).

## Deliverables

- analog166_routed.gds (final), analog166_routed_nofill.png
- analog166_augmented.spice (pins aligned, 136 ports)
- eco166.py, audit166.py/.json, make_spice166.py,
  polygon_check166.py, classify_drc166.py, render166.py,
  run_verify166.sh, probe166.py
- drc166.log/.lyrdb, drc166_classified.txt, lvs166.log/.lvsdb,
  extracted166.cir
