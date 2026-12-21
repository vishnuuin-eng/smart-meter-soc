# P1 Regulated/Replica Bias Campaign — executed within owner-approved cap

**Verdict: CONDITIONAL_PASS (bounded research) for replica bias as the
production-direction fix; one marginal FAIL row retained (REG ss+V3.0 SC
503.6 µV vs 500 limit); OWNER_APPROVAL_REQUIRED for adoption/recentring
re-verify. NOT adopted, NOT signoff/freeze/tapeout, production HOLD,
nothing pushed (parent pushes). F5 preferred research / candB fallback
unchanged; 85 dB retained; fnoicor=1 + 20 mV FAIL retained all variants.**

**Budget: 83 / 84 evaluations consumed** (`ledger.json`). Counting rule
(conservative): every ngspice invocation = 1, incl. Phase-0, sizing,
failed MC-loop decks (3), verify, afe3, probes. 1 evaluation unspent.
Identical conditions (GF180MCU, Day-2/CP008 harness methods) for
REG vs F5 vs candB. Thresholds preserved: SC dx err ≤500 µV, PM ≥28°,
SNDR 201 mV fnoicor0 ≥85 dB (analytic ND estimate, Day-2 formula).

## Design (REG, experimental `bias_gen_reg_p1_exp.spice`)
F5 OTA unchanged. Rnb/Rpb deleted; proper diode-replica stacks:
- nb_cascn: PMOS mirror source 10/2 (gate pb_tail) → diode NMOS cascode
  replica 60/4 (bulk=source) over diode NMOS fold replica 22/7.9.
  nb tt **1.629 V** (F5 1.624). One centring knob = cascode-replica W
  (40→1.660 V, 80→1.609 V measured; 60 chosen).
- pb_cascp: NMOS mirror sink 22/7.9 (gate pb_fold) ← diode PMOS cascode
  replica 120/4 (bulk=source) + diode PMOS source replica 30/2, i.e.
  replica of F5 mirror stack; pb tt **1.383 V** (= OTA na). Consumer
  audit: pb_cascp has **no consumer** in ota_fc_v3/sd_mod2/afe3 (only
  legacy v1/v2 OTA); regulated symmetrically anyway, value is
  na-replica, not the legacy resistor value 1.837 V.
- Sizing iterations that failed and were rejected (counted): naive
  mirror source into the *existing* stack gave nb 2.058 V — existing
  stack is not a replica (cascode bulk=vss body effect, fold-ref gate
  =pb_fold, resistor forced it toward triode); cross-cascoded variant
  latched to nb=pb=1.229 V. Proper diode replica fixed both.
- No servo (R3) needed/triggered; no resistor in either bias path ⇒
  resistor absolute-tolerance term deleted by construction.

## Phase 0 — ideal-nb window (6 decks)
SC dx err ff+V3.6: nb 1.40/1.55/1.70/1.85 V → 10.5/10.6/11.2/30.1 µV;
ss+T−40 °C: 1.40→9.8, 1.85→5.6 µV. SC window is wide (≥1.40–1.85 V);
binding constraints are headroom rows (na−nd1, ss+V3.0), not nominal SC.
Window >±50 mV, so no pre-design escalation.

## Headline (measured ngspice, identical rows)
| metric | REG (replica) | F5 (R140k) | candB (R111k) |
|---|---|---|---|
| nb_cascn V tt/ss/ff | 1.629/**1.859**/**1.399** (Vgs-tracking) | 1.624/1.626/1.621 | 1.967/1.970/1.964 |
| pb_cascp V tt (afe3 ss/ff) | 1.383 (1.121/1.645) | 1.837 | 1.837 |
| Int1 SC µV tt/ss/ff | **10.4/7.7/9.8** | 11.5/11.3/11.3 | 100/103/432 |
| SC ff+125 °C / ff+V3.6 µV | 139.6/**11.2** | 137.7/210.2 | 912/2134 FAIL |
| SC ss+T−40 / ss+V3.0 µV | 69.8/**503.6 FAIL** | —/**7.1** | —/— |
| Tolerance SC ff+V3.6 µV | src ±10%: 11.1/11.3 PASS | R−20%: **1992 FAIL**, R+20%: 13.2 | R−20%: **2856 FAIL** |
| Gain dB / GBW MHz / PM° tt | 69.47/24.94/30.8 | 69.47/24.97/31.0 | 69.13/23.32/29.1 |
| PM° ss/ff; ff+V3.6 | 32.0/28.6; 28.6 | 30.5/29.1; 29.3 | 30.7/29.4; — |
| Flicker ND µV f0 tt/ss/ff; f1 tt | 4.717/5.045/4.418; 15.92 | 4.717/5.039/4.422; 15.92 | 4.761/5.100/4.454; 16.03 |
| SNDR est. 201 mV f0 tt/ss/ff dB | 87.89/87.44/88.32 PASS | 87.89/87.45/88.31 | 87.62/87.16/88.06 |
| SNDR f1 tt; 20 mV tt dB | 78.83; ~67.9 FAIL retained | 78.83; 67.9 FAIL | 78.74; ~67.7 FAIL |
| na−nd1 mV tt/ss/ff | 514/**135**/894 | 519/366/672 | 174/64/326 |
| Power mW/OTA+bias tt | 0.5149 (+2.6 µW vs F5) | 0.5123 | 0.5140 |
| Gate area µm² OTA+bias | 5107 (no resistors) | 4474 + Rnb/Rpb layout excl. (est. 4–50 kµm² pair by poly type) | 6240 + resistors excl. |
| nb PSRR Δnb/ΔVDD @100 Hz | **0.00148** | 0.989 | 0.990 |
| Output PSRR dB @100 Hz/10 k/1 M | 108.8/98.1/58.2 | 109.9/97.7/60.5 | 106.7/96.4/59.2 |
| nb noise onoise_total µV (10–10 MHz, Cnb2p) | **69.8** | 209.3 | — (same class as F5) |
| pb noise onoise_total µV | **65.8** | 116.7 | — |
| Int2 single-transfer resid µV tt (ff) | −63 (−70) PASS | −57 | −84 |
| Startup | nb/pb settle in-window, no latch, ramps 1 µs/100 µs/10 ms; nb_max = final (no overshoot) | 100 µs OK | 100 µs OK |

F5/candB rows reproduce Day-1/Day-2 numbers (SC, PM, ND, SNDR),
confirming identical conditions. REG temp: nb tt+125 °C = 1.512 V,
pb = 1.530 V (Vgs temp tracking); SC ff+125 °C passes (139.6 µV).

## All six AFE OTAs (afe3 OP, 3 ch × Int1/Int2)
REG tt/ss/ff + F5 tt fresh: all six REG OTAs at cell OP — nb
1.629/1.859/1.399 V tt/ss/ff **including bandgap-fed ch-V Int1**
(F5 ch-V nb was 1.670 V vs 1.624 others; replica also regulates out
bandgap-current difference). Worst-device sat margin all-six:
REG **+367 tt / +229 ss / +505 ff mV**, F5 tt +367 mV. pb_cascp
1.383/1.121/1.645 tt/ss/ff. Comparator bias pb_t1/pb_t2 identical
REG vs F5 (1.9410/0.8773 tt; 1.7929/0.9942 ss; 2.0889/0.7607 ff) —
comparator not fed by bias_gen, decision behaviour unchanged
(Day-2 tran retained). vcm/vref 1.650/1.216 V unchanged. candB afe3
not run (cell-level identical compare only; disclosed).

## The one FAIL row + recentring probe
REG nb tracks Vgs: ss nb 1.859 V erodes na−nd1 to 135 mV and
ss+V3.0 SC = **503.6 µV FAIL** (F5 same row 7.1 µV; REG ss nominal
7.7 µV, ss+T−40 69.8 µV pass). Replica over-tracks at ss/low-VDD.
Probe (2 decks, not a re-verify): cascode-replica W60→120 lowers
ss nb to 1.811 V, na−nd1 181 mV, ss+V3.0 SC **412 µV PASS**.
Recommendation: recentre W≈90–120 and re-run bounded verify matrix
under new approval before any adoption; do not adopt W60 as-is.

## Mismatch
MC σ **not measured**: ngspice agauss does not resample per `op`
within a deck (60 unrolled ops = 1 draw: REG offset draw +0.258 mV,
nb draw +1.3 mV vs nominal; while-loop form failed, 3 decks counted).
Prior σ retained: F5 offset σ≈0.61 mV, candB ≈0.57 mV (Day-2/CP008,
individual-deck MC). REG mismatch evidence within cap = mirror-ratio
±10% SC tolerance PASS (11 µV) + single nb draw. Proper REG MC
(individual decks, N≥60) is a required follow-up, not claimed here.

## PASS / FAIL / BLOCKED
- **PASS:** resistor-tolerance failure class deleted (F5/candB R−20%
  ff+V3.6 FAIL 1992/2856 µV → REG mirror ±10% 11 µV); supply tracking
  deleted (Δnb/ΔVDD 0.989→0.00148, ff+V3.6 SC 210→11 µV); nb/pb noise
  3×/1.8× lower; SNDR f0 ≥85 dB tt/ss/ff, PM ≥28° incl. ff+V3.6;
  SC ≤140 µV all rows except ss+V3.0; startup 3 ramps no latch;
  all-six-OTA OP margins ≥+229 mV; power +2.6 µW/OTA (within
  +20 µW acceptance); area fully accounted, no excluded resistor.
- **FAIL retained:** REG ss+V3.0 SC 503.6 µV (W60 centring);
  fnoicor=1 SNDR ≈78.8 dB and 20 mV ≈67.9 dB all variants;
  F5/candB resistor −20% and candB stress rows (pre-existing).
- **BLOCKED / owner:** adoption (atomic 6×OTA+6×bias swap only, with
  F5 decision A1); recentring W90–120 + re-verify approval; REG
  mismatch MC σ; pb_cascp value change 1.837→1.383 V disposition if
  any legacy consumer revives; layout matching/PEX of replica devices
  (same finger width/orientation/dummies required or mismatch
  estimate void); silicon correlation; RD-012/G0/Python3.13 unchanged.
  No signoff/freeze/tapeout/compliance claim.

## Files
`REPORT.md`, `results.json`, `ledger.json` (83/84), `scripts/p1.py`,
`bias_gen_reg_p1_exp.spice`, `afe3_reg_gen.spice`, `decks/`, `logs/`,
`MANIFEST.sha256`. Raw waveforms deleted after metric extraction
(regenerable from decks+script).
