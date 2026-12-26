# Mission093-B — real clock-gen + LDO 2-cap qualification
2026-12-26. GF180MCU 3.3 V smart-meter AFE, schematic only, layout gated,
no push, production HOLD, ≤105 °C. ngspice-42
(`~/workspace/tools/ngspice42/usr/bin/ngspice`). Labels: [M] measured in
deck, [E] arithmetic/proxy, [P] proposal, [U] idealised/unqualified.
Inputs: mission091_SUMMARY, mission091_pga/REPORT (cmd+8 ns, div=cmd+25 ns,
B guard+10 ns, skew budget ~6 ns, gain sensitivity ~0.18 pp/ns),
mission091_comp_ldo/REPORT (gb_cc2_cfb2, PM 37–66° light load, PSRRmin
≥28.4 dB, Iq 451 µA, bleeder variant PM≥51° Iq 650 µA, 2 ext caps),
mission090 summaries. Owner: 2-external-cap LDO ACCEPTED.
Decks/scripts/results in this dir (`scripts/run093.py`,
`scripts/analyze093.py`, `scripts/run093_ldo.py`, `src/clockgen093.spice`,
`results/*.json`); raw/ 2.8 GB regenerable, excluded from MANIFEST.sha256.

**Headline: (1) Clock-gen — real transistor delay tree integrated into the
PGA passes gain/asym at all 4 corners open-loop (fixed iref=12.5 µA) after
Rf recentre 16.510k→16.186k: gain −0.27…+0.34 %, asym ≤0.399 %,
ripple 26–32 mVpp [M]. PVT chbr-lag span is 51.5–65.7 ns across
6 corners — i.e. the ~6 ns skew budget is NOT met as an absolute-delay
spec, yet the integrated gain/asym gates pass because the operating point
was re-centred (faster line + Rf) where asym is insensitive; DLL/
calibration is therefore not mandatory for gain, but ff oxide bound
3.62 V (≈3.6 V TG limit) and ssm40 asym margin are retained risks.
(2) LDO — gb_cc2_cfb2 as-is is NOT ceramic-safe (091 ESR=0.5 Ω assumption):
at ESR=0.05 Ω light-load peaking 7.6–8.7 dB, zero-load PM ~8–11°.
Fix found by re-screen: Miller Rz 5k→100k + bleeder 100 µA + Rpre 10→5 Ω
+ Cout 150 nF eff: PSRRmin ≥30.2 dB, peaking ≤2.6 dB, PM(inj) ≥59° at
light load, all 6 corners × 0–5 mA [M], Iq 551 µA. Bleeder 50 µA is the
passing floor (Iq 501 µA), 100 µA recommended for margin; bleeder is
mandatory if load can reach ~0. Failures retired: 2 schematic-level
(clock-gen ideal-source dependence; LDO light/zero-load PM at ceramic
ESR). AFE/LDO NOT_QUALIFIED for production (below).**

## Web research basis (cited)
- Non-overlap generation: cross-coupled NOR with delayed feedback — each
  phase rises only after the other has fallen through the delay; gap set
  by inverter/NOR delay, must exceed clock-wire skew
  (https://www.skillsurf.org/art_of_aicd/chapters/18-switched-cap/ ;
  https://www.omarelsawy.com/notes/analog-design/switched-capacitor-circuits/switched-capacitor-circuits/).
  Our sequence is not symmetric non-overlap (091 has guard on one
  transition, overlap on return), so a tapped delay tree from one master
  edge was used instead, preserving relative tracking.
- PVT-independent delay needs a locked/calibrated line: current-starved
  delay elements under DLL control (master line + replica channels,
  element delay adjustable ~0.5–2× nominal over PVT)
  (https://ris.utwente.nl/ws/portalfiles/portal/5330536/24-HugoFurtado.pdf).
  Measured here: fixed-current starved delay already cancels most
  process/temp variation (delay ≈ C·ΔV/I); residual span is mostly Vdd.
- LDO stability/ESR: ESR zero f=1/(2π·ESR·Cout) adds phase lead; too-low
  ESR (ceramic, mΩ) pushes the zero past crossover and light-load PM
  collapses; datasheets specify an ESR window or ceramic-stable design
  (TI SLVA115/SLVA759 via
  https://www.ti.com/lit/an/slva759/slva759.pdf?ts=1720031423930 ;
  https://100nf.com/articles/ldo-stability-and-noise/).
- MLCC derating: Class-II X7R capacitance falls with DC bias (TDK typical
  −10…−70 %), temperature ±15 %, ageing; effective capacitance at bias,
  not nameplate, must meet the design value
  (https://www.2ndelectronics.com/mlcc-capacitance-loss-dc-bias-ageing/ ;
  TI TLV700xx-Q1 effective-capacitance guidance
  https://www.ti.com/document-viewer/TLV700XX-Q1/datasheet/GUID-2807CCC5-C616-49B8-AD65-747519BB0572).

# 1. Clock generator

## 1.1 Timing target re-derivation [M]
091 ideal timing (rel. cmdA fall): divA +25, cmdB +42, divB +67,
chbr +68.5/+80 (fall/return, asymmetric), chbr_b +75.5/+80 ns.
A tapped delay line naturally gives symmetric both-edge delays, so the
symmetric idealisation was requalified integrated (w1.25, Rf16.510k,
real bootstrap driver, dv −20/0/+20 mV, 24.4 µs tran):
- symideal (guard42, lag68.5): gain +1.26…+1.80 %, asym ssm40
  **0.553 % FAIL** (>0.5), ripple 34–46 mVpp.
- chbr-shift sweep (tt27/ss105): gain sensitivity −0.16 pp/ns of chbr
  delay (sign opposite cmd shift, consistent with 091 +0.18 pp/ns);
  asym rises with chbr delay (tt 0.007 % @−25 ns → 0.532 % @+25 ns).
- Guard/lag grid: g42l79 gain +0.33…+0.79 asym ssm40 0.739 FAIL;
  g51l68 gain +1.63…+2.04 FAIL; **g60l79 gain +1.18…+1.67 %,
  asym 0.21…0.40 %, ripple 26–30 mVpp — all pass**; g68l90 gain
  +0.74…+1.25, asym ≤0.497 (ssm40 margin 0.003 pp — rejected);
  duty −12/−24 ns variants: negligible change (falsified as asym lever).
Target adopted: **div +25, guard 60, chbr lag 79.5, divB +85,
chbr_b +86.5 ns**, then superseded by §1.3 operating point.

## 1.2 Circuit (`src/clockgen093.spice`) [M/P]
Single tapped current-starved delay line from master `m` (=cmdA waveform
from digital divider [U: divider/master clock not designed], period
2.441406 µs): 10 non-inverting units (starved inverter, Cunit=180 fF
ideal cap [U: MIM/MOS cap + parasitics owed], + sharpening inverter),
unit ≈8.5 ns nominal. Taps: 3→divA, 7→cmdB, 9→chbr, 10→divB/chbr_b.
cmdA = buffered m (line starts at cmdA, taps relative to cmdA output);
complements via delay-matched inverters (ccomp=150 fF); chbr/chbr_b via
level-down inverters from v16=1.6 V rail fixture [U: 1.6 V source owed —
bandgap/LDO-derived vrefcm candidate]; en-gated output buffers force all
cmd/div/chbr low at en=0 (startup safe state, §1.4). Bias: pb/nb diodes
+ ideal iref sources [U: iref generation/DLL not in deck; iref is the
calibration knob]. Two design bugs found and fixed by simulation:
pfet bulk tied to starved node forward-biased the source junction
(bypassing the starved device, fall 1.3 vs rise 8.8 ns/unit) and
divA/cmdB polarity (unit is non-inverting). Rise/fall balance trimmed by
diode widths (pfet 2.2 µ, nfet 0.92 µ).
Load-realistic standalone decks drive the actual 091 bootstrap drivers +
TG gate replicas + chbr demod gates.

## 1.3 PVT delay/skew + integrated verdict [M]
Standalone, load-realistic, 50 %-crossing delays rel. cmdA fall:
| corner (Vdd) | iref µA | divA | guard cmdB | chbr lag fall/return | Idd* µA |
|---|---:|---:|---:|---:|---:|
| ss105 (3.0) | 9.5 | ~25 | ~58 | ~72/75 | ~35 |
| ssm40 (3.0) | 9.5 | 24.8 | 62.3 | 71.7/65.0 | 36.5 |
| tt27 (3.3) | 9.5 | 26.4 | 66.8 | 76.3/76.6 | 45.7 |
| ffm40 (3.6) | 9.5 | 26.4 | 69.2 | 80.5/75.8 | 67.7 |
| ss105 | **12.5** | 20.7 | 55.2 | 58.8/58.0 | 39.9 |
| ssm40 | **12.5** | 20.6 | 50.7 | 57.1/51.5 | 42.1 |
| tt27 | **12.5** | 20.1 | 53.1 | 58.6/58.1 | 53.2 |
| ffm40 | **12.5** | 21.1 | 55.8 | 63.0/59.3 | 70.5 |
| ff105 (3.6) | **12.5** | 21.4 | 59.4 | 64.5/65.7 | 64.2 |
| tt105 (3.3) | **12.5** | 21.0 | 56.4 | 60.5/62.1 | 51.1 |
*Idd includes bootstrap drivers + bias branches in standalone deck.
Mismatch MC (n=12, iref12.5): chbr lag σ 1.27 ns tt27 / 0.98 ns ssm40,
guard σ 1.16/0.95 ns [M, bounded].
**Skew verdict vs ~6 ns budget: FAIL as absolute delay** — lag span
51.5–65.7 ns (14.2 ns) over 6 corners at fixed iref; even centred,
±7 ns > 6 ns. Residual is mostly Vdd (delay ∝ Vdd/Iref): an iref
∝ Vdd (resistor-set) or DLL lock to a master-clock fraction [P] would
cut it; calibration iref range to hold lag=79.5 ns at the §1.1 point was
8.05–9.95 µA over corners [E interpolation of measured grid].
**But integrated gates pass open-loop at a re-centred point** — faster
line (iref12.5, guard ~51–59, lag ~52–66) moves asym down (ssm40
0.582→0.388 %) at gain cost (+1.73…+2.32 %), absorbed by Rf recentre:
| integrated, real clockgen+driver | ss105 | ssm40 | tt27 | ffm40 |
|---|---:|---:|---:|---:|
| gain err % (iref12.5, Rf16.186k) | −0.25 | +0.34 | −0.10 | −0.27 |
| asym % | 0.258 | 0.399 | 0.076 | 0.025 |
| ripple mVpp @+20 mV | 27.2 | 25.9 | 29.4 | 31.8 |
| offset µV in-ref | −4.0 | +1.9 | −0.5 | −4.2 |
| Idd mA (PGA+driver+clockgen) | 0.361 | 0.365 | 0.373 | 0.390 |
| TG oxide bound settled V | 3.04 | 3.13 | 3.31 | **3.62** |
vs 091 ideal-source candidate gain −0.24…+0.90 %, asym ≤0.380 %,
ripple 47–50 mVpp, Idd 0.327–0.334 mA: clockgen costs +26–56 µA [E],
ripple improves, gain centre improves, asym ssm40 margin similar.
Intermediate points retained as evidence: iref9.5/Rf16.510k gain
+0.77…+1.72 asym ssm40 0.582 FAIL; per-corner calibrated iref
(8.7–9.35 µA) asym ssm40 0.724 FAIL — calibration to lag79.5 is the
wrong target; do not retry. Strong output buffers (wp16/8) falsified:
cmd slew 0.4 ns, chn plateau ff 5.19 V; weak buffers (wp2/wn1, cmdB
slew 6.2–10 ns) adopted, chn ff plateau 4.91 V standalone.

## 1.4 Startup [M]
Vdd ramp 0→Vdd/5 µs, en at 6 µs, iref12.5: pre-en cmd/div/chbr ≤1 mV
(clamped), post-en normal sequencing; chn all-time max 4.36 ss105 /
4.72 tt27 / **5.05 ffm40 V** (>5 V driver device rating bound — retained
risk, cf. 091 startup 4.92 V thin margin); chn pre-en sits at Vdd
(driver precharge, TG on during startup — POR/bias_valid gating owed).
chbr overshoot to 1.70–1.76 V on 1.6 V rail (coupling) [M].

## 1.5 Clock-gen PPA / owed
Area [E]: 10 units ×180 fF = 1.8 pF caps ≈900 µm² MIM + ~90 small
devices + buffers ≈1.5–2k µm² total. Power: clockgen+bias ≈20–40 µA
[E from Idd delta]. Owed [U]: master divider + duty source, iref
generation (bandgap current vs Vdd-proportional vs DLL — decision
affects lag span), v16 rail source/PSRR, Cunit real cap + layout
matching/PEX, jitter (supply-noise sensitivity of starved line),
resistor-ratio MC + fold/THD re-run at Rf16.186k, oxide clamp for ff
startup/plateau, en/POR sequencing integration. Rf16.186k recentre
must be adopted with the clockgen (not with 091 ideal timing).

# 2. LDO — gb_cc2_cfb2 qualification + bleeder + BOM

## 2.1 Baseline re-measured, ceramic ESR exposed [M]
Corners now include Vdd_in (ss 3.0 / tt 3.3 / ff 3.6 V; 091 used 3.3 V
flat), 6 corners (ss105/ssm40/tt27/ffm40/ff105/tt105), loads
0/0.05/0.1/0.5/1/5 mA, PSRR 100 Hz–10 MHz, PM by series injection [E:
Cfb feedforward makes injection PM >90°/no-crossing at ≥0.5 mA an
artifact — peaking + step decide there, as 091], vref=1.216 V fixture.
gb_cc2_cfb2 (Cc2p Cfb2p Rz5k, Rpre10 Cpre100n Cout100n ESR0.5):
PSRRmin worst 28.0 dB (ss105 5 mA), vout 2.4924–2.4967 V, Iq 451 µA,
dropout 50 mV-droop Vdd ≤2.58 V @5 mA ss — 091 reproduced.
**At ceramic ESR=0.05 Ω: tt27 0.05 mA PM 37°, peaking 7.6 dB; zero load
PM 8.8° tt27 / 11.0° ffm40, peaking 13.4–17.2 dB — near-oscillation if
load disconnects.** ESR sweep tt27 0.05 mA: ESR 0.01/0.05/0.1/0.5/1/2/5 Ω
→ PM 36/37/38/43/50/63/106°, peaking 7.8/7.6/7.4/5.8/4.2/2.2/0 dB.
Cout(eff) 68 nF/ESR0.05: ss105 5 mA PSRRmin 17.8 dB FAIL vs provisional
20 dB; 100 nF: 22.3 dB; 150 nF: 25.1 dB. Bigger Cout worsens light-load
PM (470 nF PM 23° tt). Cpre47n > Cpre100n and Rpre5 > Rpre10 for PSRRmin
(notch placement, Rpre·Cpre ≈0.5 µs optimum) [M].

## 2.2 Bleeder decision quantified [M]
Zero/light load, gb_cc2_cfb2 (ESR0.5, Rpre10, Cout100n):
| bleeder | Iq µA | PM tt27 0 mA | peak tt27 0 | PM tt27 0.05 mA | PSRRmin light worst |
|---:|---:|---:|---:|---:|---:|
| 0 | 451 | 8.8° | 14.5 dB | 43° | 32.0 dB |
| 50 µA | 501 | 43° | 5.8 dB | 55° | ~37 dB |
| 100 µA | 551 | 55° | 5.8 dB | 63° | 36.2 dB |
| 200 µA | 651 | 70° | 5.3 dB | 77° | 35.2 dB |
| 350 µA | 801 | 88° | 5.0 dB | 94° | 34.0 dB |
Bleeder alone cannot fix peaking floor ~5 dB (tt/ff). With final
compensation (§2.3): bleeder 0 → tt27 0 mA PM 9°/peak 15.8 dB FAIL;
50 µA → PM 50°/3.3 dB PASS; 100 µA → PM 70°/1.9 dB; 200 µA → PM 101°.
**Decision: bleeder mandatory (zero-load), 50 µA floor, 100 µA adopted
(+100 µA = +22 % Iq for PM margin 50→70°); 200 µA not justified.**
Bleeder = on-chip poly R ≈24.9 kΩ (100 µA @2.493 V) [E area ~400 µm²].

## 2.3 Compensation fix + final candidate [M]
Re-screen at ESR0.05/bleed100/Rpre5/Cout150n (28 variants): Cc/Cfb/Cff/
ibuf/pass/Rg/Cfo changes falsified or marginal; **Rz (Miller nulling)
5k→20k/50k/75k/100k: tt27 0.05 mA peaking 8.0→6.2/3.7/2.3/1.2 dB,
PM 43→50/64/75/86°, PSRRmin improves 40.5→46.6 dB**; Rz150k peaking
~0 but PSRRmin falls, Rz300k UGB lost — rejected. Rz100k adopted
(±20 % tolerance 80–120k verified: peaking ≤2.1 dB, PSRRmin ≥30.4 dB).
**Final: gb (kscale2 ibuf200u buf32) Cc2p Cfb2p Rz100k Cff10p +
bleed100µA + Rpre5Ω + Cpre100n eff + Cout150n eff, ESR0.05 nominal:**
| metric [M] | result (6 corners × 0–5 mA) |
|---|---|
| PSRRmin 100 Hz–10 MHz | **≥30.2 dB** (worst ssm40 5 mA); @100k ≥44.2, @819.2k ≥30.5 dB |
| peaking vref→out | ≤2.6 dB (tt105 0 mA); ss corners ~0 dB |
| PM injection [E] light load | ≥59° (tt105 0 mA); ≥0.5 mA no-crossing artifact, peaking ≤0 dB |
| vout / Iq | 2.493 V nom; Iq 551 µA (451+100 bleeder) |
| load step 0.05↔5 mA | dip −10.4 mV ss105, overshoot +7.7 mV, settle10mV immediate, settle1mV ≤12.4 µs (down-step tail) |
| line step 3.0↔3.6 V | ≤9.9 mV excursion; ripple PSRR tran 30.5–64.9 dB (100 mVpp in) |
| dropout | 50 mV-droop Vdd 2.44–2.56 V; vout@3.0 V ≥2.4926 V |
| startup | no overshoot >0.8 mV; t90 13–20 µs (10 µs ramp); **inrush 58–94 mA peak — no current limit, retained risk** |
Line regulation −3.9…+0.3 mV/V, load regulation ~0.5 mV/5 mA [M/E].

## 2.4 BOM specification (2 external caps, owner-accepted) [M+E+P]
- **Cpre: effective ≥47 nF at 3.3 V bias** (47/100/220 nF eff all
  PSRRmin ≥29.7 dB final-comp); recommend **220 nF nominal X7R ≥10 V,
  0805**, verify ≥100 nF effective at 3.6 V/temp from vendor DC-bias
  curve. Pin for vpre node required (Rpre on-chip 5 Ω).
- **Cout: effective 100–330 nF at 2.5 V bias, ESR 0.01–1 Ω**
  (68 nF eff PSRRmin 24.9 dB still passes provisional 20 dB; ESR 2 Ω
  25.7 dB, ESR 5 Ω 17.2 dB FAIL — specify ESR ≤1 Ω, ceramic MLCC fine,
  no series resistor needed); recommend **220 nF nominal X7R ≥10 V,
  0805** targeting ~150 nF effective. Larger nominal (330 nF eff)
  PSRRmin 35.4 dB but peaking 2.8 dB — acceptable alternative.
- Voltage rating ≥10 V both (derating for DC-bias loss + transients);
  X7R −55…+125 °C; placement/ESL and pin count owed at board level [U].
- On-chip: Rz100k poly (~1.6k µm² [E]), bleeder 24.9k, Rpre5Ω,
  Cc2p+Cfb2p+Cff10p caps as 091. Iq 551 µA total is the PPA cost
  (gb bias 451 µA dominates; RC-only LDO was 113 µA at PSRRmin ~18 dB).

## 2.5 LDO owed / retained
No owner LDO spec (PSRR/PM/Iq/dropout/load range) — 20 dB/45° gates are
provisional [E]. Owed: mismatch/global MC (Rz/Cc/Cfb poly/MIM spread),
vref/bias real source (bandgap noise/PSRR transfer, Kim warning),
current-limit/soft-start for 94 mA inrush, short-circuit, thermal,
ESL/board parasitics, PEX, load spectrum beyond 5 mA / capacitive load
range, startup into pre-biased output. Down-step settle1mV tail
8–12 µs retained (ringing decay, no oscillation).

# Verdict
- Clock-gen: **schematic candidate passes integrated gain/asym/ripple
  open-loop at iref12.5 µA + Rf16.186k**; absolute skew budget ~6 ns
  NOT met (14 ns PVT span) — pass is by operating-point centring, not
  delay accuracy. DLL/calibration optional for gain, required only if
  absolute phase vs ADC sampling must hold. Oxide ff bound 3.62 V +
  startup chn 5.05 V retained.
- LDO: **final candidate (Rz100k + bleed100µA + Rpre5 + Cpre100n/Cout150n
  eff) passes provisional PSRR/PM gates at ceramic ESR, all corners/
  loads**; bleeder 100 µA adopted (50 µA floor); BOM above.
- Failures retired: 2 schematic-level. Production HOLD, layout gated,
  nothing pushed. Next: iref/v16/master-clock source design + oxide
  clamp, Rf16.186k fold/THD/MC re-run, LDO MC + current limit, then
  full AFE PVT/MC.
