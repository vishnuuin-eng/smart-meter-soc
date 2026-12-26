# Mission 097 — LDO only: divider matching, inrush, backfeed, peaking

Status: **CONDITIONAL_PASS / NOT_QUALIFIED, schematic only, layout gated,
production HOLD, no push.** GF180MCU 3.3 V, gates at <=105 C. Base is the
Mission 095 current-limit candidate. No AFE PVT/MC and no layout were run.

## Final candidate

`results/choice097.json`: Cc=3 pF, Cfb=6 pF, Rz=150 kohm, precharge switch
prem=100 (two back-to-back PMOS, W10/L0.5, m=100 each), Cgpre=5 pF,
Rgpd=3.3 Mohm, reverse comparator cmpa=1/cmpb=2/pullm=8, divider unit
W1 um x L135.229 um. External fixture: Rpre=5 ohm, Cpre=100 nF effective,
Cout=150 nF effective, ESR=0.05 ohm, 100 uA bleeder. Vout nominal 2.493 V,
Iq 579 uA at tt27 zero load (095: 551 uA; comparator/attenuators cost ~28 uA).

## 1. Divider matching — closed at schematic/scenario level

Ideal 1.05M/1.00M divider replaced by 41 unit `ppolyf_u` elements
(~50 kohm each): R1=21 units, R2=20 units, same width/orientation.
Common-centroid interdigitation + dummies remain layout requirements.
Divider drawn area ~5.55k um2 before spacing/dummies.

The open PDK gives no Pelgrom coefficient (`mis_r=0` default), so mismatch
is a scenario: sigma_unit=0.081% (area-scaled from the 095/096 assumption),
plus 3x/5x worse scenarios, with transistor mismatch+global enabled.
Valid-OP results (degenerate OP latch samples excluded, see Limits):

| scenario | n valid/n | mean V | sigma | min-max V |
|---|---:|---:|---:|---|
| x1 | 64/80 | 2.492965 | 1.522 mV | 2.488913-2.496828 |
| x3 | 32/40 | 2.493248 | 2.103 mV | 2.487211-2.497394 |
| x5 | 34/40 | 2.492692 | 2.276 mV | 2.488382-2.497611 |

3-sigma at x1 is 4.57 mV (0.18%), inside the provisional +/-1% (25 mV) gate;
even x5 3-sigma is 6.83 mV. Divider matching no longer dominates vout sigma
(095 passive scenario: sigma 3.72-10.64 mV). Not foundry-qualified: Pelgrom
coefficient, gradient/layout matching and trim need are still owed.

## 2. Inrush — closed at schematic level

Back-to-back PMOS precharge switch between Rpre and Cpre/pass supply, body
tied to max(vsw,vpre), gate held by Cgpre on fast ramps and pulled down by
Rgpd (soft-start), reverse comparator + Xrev for reverse blocking.

- Startup peak, tt27/0.1 mA: **26.93 mA at 1 us ramp, 26.91 mA at 10 us**
  (095: 286 mA at 1 us, Cpre-dominated; 53.9 mA at 10 us).
- Worst startup peak across tt/ss/ff corners and 0.1/5 mA loads: 35.50 mA
  (ffm40, 1 us ramp). Settle to 10 mV at 10 us ramp: <=103.5 us
  (ss105/5 mA); tt27/0.1 mA 73.9 us. Overshoot 0 mV in all startup decks.
- Cold startup ssm40 (0/0.1/5 mA, 1-10 us ramps) reaches 2.492-2.494 V,
  peak <=22.31 mA, settle <=105.5 us.

Trade-off retained: settle is slower than 095 (<=30.5 us at 10 us ramp)
because soft-start now limits Cpre charging; ss105/5 mA settle 103.5 us
slightly exceeds the provisional 100 us gate.

## 3. Backfeed — prebias closed, brownout improved but retained

- Prebias (Cout precharged 1.0/2.493/3.3/3.6 V, tt27; 3.6 V ffm40;
  3.3 V ss105; 1/10 us ramps): worst backfeed **-1.55 mA**
  (095: -342 mA at 3.6 V tt27, -360 mA ffm40). No overshoot above prebias;
  settles to 2.493 V in <=66.5 us.
- Brownout (tt27): dip to 2.6 V/10 us backfeed -27.97 mA (0.1 mA load),
  -23.11 mA (5 mA), vout held >=2.454 V, recovery peak <=32.71 mA;
  dip to 1.0 V/50 us at 5 mA backfeed -34.92 mA, vout min 1.011 V,
  recovery 56.7 us at 25.77 mA peak (095 deep-dip backfeed ~-206 mA,
  recovery inrush ~202 mA). Three brownout decks timed out (240 s) and are
  retained as timeouts, not passes.
- A stronger comparator (cmpb1/pull32) cut brownout backfeed to
  -9.93/-15.20 mA but was **rejected**: it produced degenerate OP latch at
  ffm40/ssm40 normal loads. Normal-operation margin was kept over brownout
  peak. Brownout backfeed is therefore improved ~6x, not eliminated;
  board/supply specification or a faster reverse-block loop is still owed.

## 4. Peaking — closed at schematic/scenario level

Compensation retuned for the real divider (substrate capacitance) and
precharge switch: Cc 2->3 pF, Cfb 2->6 pF, Rz 100k->150k.
Lower-impedance divider variants were falsified (divl 26.6 um: peak
11.7 dB); Cc alone and Cfb alone were insufficient.

- Worst 095 tt105 zero-load passive seeds (962033/962038/962014):
  peak **<=1.59 dB**, PM(inj) >=98.3 deg (095 tail: 4.11 dB / 43.1 deg;
  097 base before retune: 5.65 dB / 38.0 deg).
- Final MC tt105/0 mA, n=50 (passive scenario + transistor mismatch/global
  + divider units): peak max **2.17 dB**, PSRRmin >=44.24 dB,
  vout sigma 1.71 mV, Iq 558-617 uA.
- Final MC ss105/5 mA, n=30: peak ~0 dB, PSRRmin >=26.35 dB,
  vout sigma 1.70 mV.
- Qual AC, 6 corners x 0/0.05/0.5/5 mA: 23/24 valid OP, PSRRmin
  >=28.43 dB, peak <=0.043 dB. The one invalid deck is the ssm40/0 mA
  degenerate OP latch (below); ssm40 startup tran passes.
- Load step 0.05<->5 mA: dip >=-9.64 mV, overshoot <=7.26 mV,
  settle1mV <=7.98 us. Dropout (50 mV droop): Vdd 2.44 V at 0.1 mA,
  2.60-2.66 V at 5 mA.

## Limits / retained failures (not qualified)

- Degenerate DC operating point exists: OP solver lands on a latch state
  (vout ~-0.56..0 V, switch off) in 16/80, 8/40, 6/40 divider-MC samples
  and qual ssm40/0 mA, despite .nodeset. Startup/brownout/prebias
  transients all reach the normal state, but bistability is a real
  schematic risk and must be removed or bounded before layout.
- Short circuit: ss105 steady 20.35 mA (provisional gate <=20 mA, thin
  FAIL), peak 311 mA from output-cap discharge, recovery 44.5 us;
  tt27/ffm40/tt105 short decks timed out. Replica clamp remains a
  large-Vsd limiter, not a precision current limit (095 semantics).
- Fixtures: ideal 1.216 V vref and ideal bias currents; Cc/Cfb/Rz/bleeder/
  sense attenuators are ideal R/C (passive spread is an assumed-sigma
  scenario). Real bandgap/bias noise+PSRR, board ESL/impedance, thermal,
  PEX, layout matching/DRC/LVS and owner LDO specification are owed.
- Iq rose 551->579 uA (tt27, zero load). Divider + precharge switch +
  comparator area is estimated, not layout-proven.

## Failures retired

Schematic-level: divider matching dominance, Cpre fast-ramp inrush,
prebias backfeed, tt105 peaking tail. Fully qualified: 0.
AFE is NOT closed; layout remains gated.
