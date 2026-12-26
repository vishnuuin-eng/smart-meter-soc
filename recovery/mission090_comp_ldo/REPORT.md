# Mission090 Workstream C — comparator kickback + LDO PSRR
2026-12-26. Schematic only, layout gated, no push, production HOLD, gates
≤105 °C, none relaxed. Labels [M] measured in deck, [E] arithmetic/proxy/
fixture, [P] proposal, [U] unqualified. Baseline mission089_aux: comp t2x2
CM kick 17.4–20.2 mV floating 2 pF NOT_QUALIFIED; LDO fp2 PSRR min
3.6–4.7 dB @5 mA, Cout100n min 10.2–11.1 dB (gap ~9–10 dB vs provisional
20 dB min gate; no owner LDO spec exists). Decks: `scripts/run090.py`
(PHASE=screen/full), blocks `src/blocks090.spice`, results
`results/results090.json`. ngspice-42, GF180MCU.

## Research basis (web, cited)
- Comparator: preamplifier before latch is the standard kickback fix
  (isolation + input-referred offset reduction, at static power cost);
  isolation/cascode devices between input pair and regeneration nodes and
  neutralization caps (=Cgd cross-coupling) are the alternatives
  (Figueiredo & Vital, IEEE TCAS-II 53(7) 2006, kickback reduction
  techniques; https://www.yumpu.com/en/document/view/11555934/kickback-noise-reduction-techniques-for-cmos-latched-/2).
  Neutralization already falsified here in mission050 — not retried.
- LDO: PSR enhancement splits into (1) supply-ripple insensitivity /
  bandwidth (cascaded pre-regulator LDO, wider loop BW) and (2) feedforward
  ripple cancellation (FFRC: inject supply ripple at pass gate/body so
  Vsg stays constant), targeting the HF PSR hump near loop crossover
  (IEEE 2024 review, https://ieeexplore.ieee.org/document/10483009;
  dual-path FFRC pre-regulator+gate-drive, Electronics 2026,
  https://www.mdpi.com/2079-9292/15/22/5268/pdf). Existing fp2 already has
  Cff=10 pF gate feedforward; this mission tests stronger FFRC, cascode
  pass isolation, RC pass-supply pre-filter, cascaded pre-regulator,
  EA-supply pre-regulation and gain/bandwidth boost.

## 1. Comparator — isolation preamp retires the CM kick at source [M]
Screen tt27, Vid=5 mV, Vcm=1.65, floating 2 pF source node (089 deck
reproduced exactly: base CM peak 18.47 mV, diff 0.46 mV [M]):

| variant | CM peak mV | diff peak mV | CM @+400 ns | delay ns | energy pJ* | static µA |
|---|---:|---:|---:|---:|---:|---:|
| base t2x2 | 18.47 | 0.46 | 15.71 | 62.9 | 52.5 | ~0 |
| base bucket 5 pF | 7.61 | 0.20 | 6.48 | 62.9 | 52.3 | ~0 |
| base bucket 10 pF | 3.86 | 0.10 | 3.27 | 62.9 | 52.2 | ~0 |
| input shrink inm2 / inm1 | 12.68 / 8.78 | 0.26/0.14 | 10.23/6.71 | 61.4/61.0 | 51.9/50.8 | ~0 |
| inm2 + bucket 5 pF | 5.16 | 0.11 | 4.16 | 61.3 | 52.1 | ~0 |
| cascode pbc 1.2/1.5/1.8 V | 18.31/18.82/31.80 | 0.36–0.63 | 15.5–29.6 | 63–67 | ~52.5 | ~0 |
| iso timing (stage1 off pre-latch, hold 0–1 pF) | 17.0–17.8 | 0.32–0.35 | ~0 | FAIL | 1.1–2.6 | ~0 |
| **preamp090 (20 µA)** | **0.99** | 0.41 | **~0** | **45.0** | 74.1 | 20 |
| **preamp + 1 pF bucket at comp input** | **0.17** | **0.10** | 0.03 | **44.1** | 73.9 | 20 |
| preamp + source bucket 5 pF | 0.42 | 0.18 | ~0 | 45.4 | 74.5 | 20 |
| preamp itail 40 µA / inm16 | 0.84 / 1.47 | 0.31/0.69 | ~0 | 45.5/44.2 | 119/70 | 40/20 |

*Energy = ∫Vdd·Idd 0.5–1.1 µs window [M]; base includes stage1 static-on
current in window, preamp includes its 20 µA continuous draw
(66 µW/ch [E]; ×3 ch = 198 µW if always on — duty-cycle/gating [P] owed).

Findings:
- **Preamp isolation works decisively**: CM kick at the source node
  18.47 → 0.99 mV (18.6×) floating, residual ~0 at +400 ns, delay improves
  62.9 → 45.0 ns (preamp gain), correct decision. With 1 pF bucket caps at
  the comparator inputs (preamp output node): **0.17 mV CM / 0.10 mV diff**
  (108× / 4.5×). Bucket area 1 pF ≈ 500 µm²/node [E @2 fF/µm² MIM].
- Mechanism identification [M]: clocked isolation (stage1 off before
  latch) does **not** reduce peak (17.0–17.8 mV) and the decision weak/wrong
  (diff <1 V, h1p wrong sign; va/vb decays through diode loads) —
  falsified; kick is dominated by stage1 turn-on drain swing coupling
  through input-pair Cgd, not latch regeneration. Cascode shielding also
  falsified (no improvement at any pbc; 1.8 V worsens to 31.8 mV,
  headroom-starved input pair).
- Input shrink is a partial, free-ish lever (inm1: 8.78 mV) but trades
  offset σ (WL 80→20 µm², σ×2 [E Pelgrom]) — not sufficient alone.
- Bucket-only path (089 ranking) confirmed but inferior: 10 pF still
  3.86 mV peak and 15.7→3.3 mV residual persists floating (charge stays);
  area 5,000 µm²/node [E]. Preamp residual is ~0 because its output
  resistance re-centres the source node through reverse isolation [E
  mechanism].

Corners [M] floating 2 pF Vid=5 mV (CM peak / diff / delay ns):
base ss105 17.42/0.52/115, ff-40 20.22/0.47/32 (089 reproduced);
preamp ss105 0.90/0.32/83, ff-40 1.07/0.47/23;
**preamp+b1p ss105 0.17/0.09/83, ff-40 0.17/0.12/23, tt27 0.17/0.10/44**
— corner-invariant. Vid=1 mV: preamp+b1p CM 0.18 mV both tt/ss, delay
56/104 ns, correct [M]; base+bucket5 Vid1m delay 65/120 ns.
Realistic source Z [M Thevenin proxy E]: preamp Rhold100k CM 0.96/0.87 mV
tt/ss (vs base+bucket5 R100k 6.14/5.05, residual 3.05/2.88 mV) — preamp
does not depend on OTA holding the node, removing the 089 timing/Z risk.
Preamp AC [M]: gain 29.3/27.8/30.7 dB tt/ss/ff, BW 7.1-7.9 MHz;
output CM 1.650 V all corners **only because Rload/tail are ideal
fixtures** (op decks preamp_op_*); real poly R ±20% alone shifts CM
∓330 mV [E] — CMFB/replica bias is mandatory before adoption [P/U].

Offset/noise [E/U]: systematic offset bracket (no mismatch) <0.5 mV for
base/preamp/inm1 (correct at Vid=+-0.5..2 mV, tt27 [M]); decision
metric is out-diff at 0.90 us (outputs precharge after clk2 falls). Random offset: preamp pair m8 L2
WL=160 µm² → σ≈0.56 mV [E, Avt=5 mV·µm assumed, GF180 Avt unconfirmed];
comp σ0.86 mV (048) referred through preamp gain → negligible [E].
Net σ estimate ~0.6 mV vs 0.86 mV base [E, MC NOT run — NOT_QUALIFIED].
Preamp input-referred noise not simulated [U]; resistor loads 165 kΩ
contribute ~52 nV/√Hz differential [E: √(8kTR) at 300 K] before pair
noise — must be checked against ADC noise budget, and preamp BW vs
integrator settling. **Preamp output CM = Vdd−(Itail/2)·Rload has no
CMFB** — PVT CM shift at comp input is the main qualification risk [U];
corners below bound it only at nominal R/tail fixtures [E fixtures:
ideal tail current, ideal resistors].

## 2. LDO — RC pre-filter / cascaded pre-reg / gain-boost close the gap [M]
Screen tt27 @5 mA (PSRR min over 100 Hz–10 MHz; 089 min was full-band,
f_min in same 0.4–1.1 MHz notch):

| variant (Cout ext) | PSRR@100k | @819k | min dB @f | verdict vs 20 dB min gate |
|---|---:|---:|---:|---|
| base fp2 (33 nF) | 30.0 | 5.7 | 3.7 @891k | FAIL (089 reproduced) |
| base (100 nF) | 29.7 | 19.0 | 10.5 @501k | FAIL |
| Cff 33/100/220 pF (100 nF) | 29.7 | 18.9/21.5/27.1 | 7.5/0.3/10.6 | FAIL — stronger gate FFRC falsified |
| cascode pass vbc1.8–2.2 (100 nF) | 29.6/29.0/6.3 | 19.3/20.2/24.9 | 10.5/10.3/−0.3 | FAIL — cascode isolation falsified, dropout unmeasured |
| EA-supply RC pre-reg (100 nF) | 29.4–29.7 | 18.7–18.8 | 10.2–10.3 | FAIL — EA path is not the leak |
| retune Cc2/10, Rz1k/20k, Cfb5/0.1 (100 nF) | 23–38 | 11.8–21.1 | −5.7…14.6 | FAIL — notch not tunable away |
| gain-boost ks2/ibuf200/buf32 (100 nF) | 39.8 | 17.6 | 16.2 @708k | FAIL, closer; Iq 451 uA |
| **RC pre-filter R10 Ω+Cpre100 nF (Cout100 nF)** | 31.0 | **33.3** | **22.7 @447k** | **PASS tt27** |
| RC R10+Cpre100 nF (Cout33 nF) | 31.4 | 20.7 | 20.2 @891k | PASS tt27 (marginal) |
| RC R10+Cpre10 nF / 1 nF (100 nF) | 29.5 | 23.4/22.8 | 13.6/12.2 | FAIL — Cpre must be ~100 nF ext |
| RC R47+Cpre100 nF (100 nF) | 39.5 | 44.7 | 35.3 | PASS, drop 235 mV @5 mA [E] |
| **cascaded pre-reg LDO 2.9 V (Cout100 nF, Cpre33 nF)** | **57.6** | **29.6** | **23.5 @501k** | **PASS tt27** |
| pre-reg Cpre1 nF (100 nF) | 57.7 | 35.0 | 27.1 | PASS tt (1 nF ext or 0.5 mm² on-chip [E]) |
| pre-reg + EA from vpre | 35.6 | 31.9 | 29.2 @100 Hz | LF PSRR collapses to 29 dB — falsified |
| **gain-boost + RC R10/100 nF (Cout100 nF)** | **44.6** | **34.7** | **33.1 @631k** | **PASS tt27, best margin** |
| on-chip Cout 200 pF / 1 nF only | 30.2 | 15.4/15.2 | −3.9/−9.1 | FAIL — external Cout mandatory |

Corners/loads [M] PSRR min dB (100 Hz-10 MHz):
| variant | tt/ss/ff @5mA | @1mA tt/ss/ff | @0.1mA tt/ss/ff | @819k 5mA tt/ss/ff |
|---|---|---|---|---|
| base Cout100n | 10.5/10.2/11.1 | 13.9/13.7/14.1 | 18.0/17.0/19.1 | 19.0/21.9/15.3 |
| RC10+100n, Cout100n | 22.7/20.9/24.7 | 21.3/19.6/23.2 | 19.7/18.1/21.5 | 33.3/35.9/30.2 |
| **gb+RC10, Cout100n** | **33.1/31.0/32.5** | **35.2/33.7/30.7** | **37.3/42.9/28.9** | 34.7/35.9/32.5 |
| gb+RC10, Cout33n | 27.5/24.6/31.1 | - | - | 33.2/27.5/35.5 |
| pre-reg33, Cout100n | 23.5/23.1/24.3 | - | - | 29.6/31.7/28.3 |
gb+RC passes 20 dB min at every corner/load measured (worst 28.9 dB);
RC alone marginal (18.1-19.7 dB at 0.1 mA tt/ss, 19.6 ss1m — FAIL there);
pre-reg passes @5 mA all corners, loads unmeasured [U]. gb+pre-reg
tt5m min 19.1 dB FAIL (interaction) — do not stack. RC22 tt min 29.2 dB
(drop 110 mV @5 mA [E]) is a middle option, corners unmeasured [U].

Stability [E approx series-injection loop gain]: base PM @5 mA
70/59/86 deg tt/ss/ff, UGB 0.34-0.51 MHz; RC PM 86/72/105; pre-reg main
loop PM 51/41/64 (pre-reg loop itself unmeasured [U]); gb PM readings
101-134 deg / no UGB crossing at ff — injection approximation not
credible for gb, do not cite; gb stability evidence is step response
below + no PSRR peaking. **Light-load PM 17 deg @0.1 mA tt (base/RC),
24 deg gb [E approx] — retained risk, pre-existing fp2 property.**
Step 0.1->5 mA [M]: dip tt -24.6/-24.8/-16.4 mV base100/RC/gb+RC,
ss105 -30.7/-30.9/-21.6 mV; settle-to-10 mV not reached within 8 us
window in any variant (overshoot tail to ~2.508 V, known fp2 tail) —
retained, gb improves dip ~30%.
Dropout [M DC sweep @5 mA]: vout 2.493 V @3.3 V all; 50 mV-droop Vdd
base 2.46-2.50 V, RC/gb+RC 2.52-2.58 V (R10 drop + gb bias shift);
vout@Vdd2.6 >=2.454 V worst ss gb. Pre-reg dropout unmeasured [U]
(2.9 V intermediate implies Vdd_min >~3.0 V [E] — likely worse).
Quiescent [M: idd-5 mA load]: base/RC 113 uA, gb 451 uA (+338 uA,
+1.12 mW [E]) — gb PSRR margin is bought with 4x Iq.

BOM/owner flags: every passing variant needs **two** external caps
(Cpre100 nF + Cout100 nF, or Cpre33 nF + Cout100 nF) or R47 drop;
on-chip Cout/Cpre at nF scale is 0.5–50 mm² MIM [E] — impossible.
Pin/BOM decision is owner's. If only one external cap is allowed,
RC R10+Cpre100 nF with Cout33 nF (min 20.2 dB tt) is the fallback,
margin thin. Dropout/idd/PM/step below.

## PPA summary
- Comparator preamp+b1p: kick CM 0.17 mV/diff 0.10 mV tt [M], delay
  44 ns [M], +20 µA/ch static (66 µW/ch) [M/E], area est. pair+loads
  ~6–8k µm²/ch incl. 165 kΩ poly loads (2×2,640 µm² [E]) + 1 pF buckets
  1k µm² [E]. Bucket-only 10 pF: 10k µm²/ADC [E], worse kick, no power.
- LDO gb+RC: PSRR min 28.9-42.9 dB all corners/loads [M], Iq 451 uA [M], area pass200+pre-reg
  none; RC variant adds R10 (small) + ext cap. Pre-reg adds second
  pass200+EA (~same as main LDO) + ext cap, best LF PSRR 57.6 dB @100k.

## Failures retired / retained (honest)
- Comparator CM-kick system risk: **retired at schematic level conditional
  on preamp adoption** (0.17–0.99 mV vs 17.4–20.2 mV, residual ~0) —
  NOT_QUALIFIED until preamp CMFB/PVT, offset MC, noise, real Int2 chain
  deck, PEX. Cascode + iso-timing + neutralization: falsified, do not retry.
- LDO PSRR-min FAIL: **retired at tt27 for RC/pre-reg/gb+RC variants**
  subject to corners/PM/dropout below and owner BOM (2 ext caps).
  Cascode pass, EA pre-reg, stronger Cff, retune: falsified.
- Production HOLD unchanged; nothing pushed; layout gated.
