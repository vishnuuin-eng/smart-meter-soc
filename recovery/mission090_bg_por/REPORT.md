# Mission090-B — BG PTAT DAC/MC + POR candidate (schematic only)
2026-12-26, GF180 smart meter, production HOLD/frozen, layout gated,
no push, ≤105 °C gates. **POR42 NOT executed** (owner-reserved);
POR section is candidate design/analytic/simulate only.
Labels: [M] measured ngspice-42 deck here, [E] arithmetic/model,
[B] behavioral element in deck, [P] proposal, [U] unqualified.
Gate: max|err| ≤1.824 mV (0.15% of 1.216 V) AND box ≤25 ppm/K,
eval −40/27/85/105 °C. Failures retired: 1 partially (PTAT actuator behavioural→transistor,
validated in MC; BG block not closed). POR raw FAIL retained.

## Research basis (web, cited)
- Orthogonal trim: offset from temperature-independent current,
  slope from temperature-dependent (PTAT) current, so the two trims
  do not interact — US 9,696,744
  https://patentimages.storage.googleapis.com/b1/b3/ef/eed79e89caeb8a/US9696744.pdf
  This is exactly the bg068 const DAC + new bg090 PTAT DAC split.
- PTAT adjustment rotates slope about 0 K, so absolute voltage moves
  too; production trim either iterates slope/offset or measures at
  two temperatures and solves both — US 7,543,253
  https://patents.justia.com/patent/7543253 and two-temperature
  trimming method US 2023/0046592
  https://patents.justia.com/patent/20230046592
  Hence closed-loop two-temp (27+85 °C) code solve + verify/iterate
  here, per 089 recommendation (90/90 seeds model, max-err ≤0.54 mV).
- POR/power-good: assertion delay after valid threshold, startup
  blanking forcing output inactive during ramp, analog settling
  before release — https://www.electronicsguide.net/foundations-and-theory/analog-electronics/mixed-signal-interface-circuits/power-on-reset-and-supervisory-circuits/
- Reference soft-start: output rises at controlled slope, soft-start
  shuts down near final value, suppresses (not always eliminates)
  overshoot — CN122614155B https://eureka.patsnap.com/patent/CN122614155B
- Bootstrapped-bias POR: independent bias at startup, POR generated
  at handover to bootstrapped bias, POR turns off startup devices —
  US 7,015,746 https://patents.justia.com/patent/7015746
  Analogous here: bias_valid gates downstream bias loads until BG
  window+dwell passes, soft-start switch ramps load connection.

## 1. PTAT slope DAC (transistor, new) — src/bg090_ptat_dac.spice
Offset-binary segmented PTAT current DAC into vref, 6 bit:
- Reference = BG core PMOS mirror gate `pg` (Icore=ΔVbe/R1 PTAT) +
  cascode bias `vbc`, tapped hierarchically `xbg.pg/xbg.vbc` in decks
  [candidate integration; production BG core must export pg/vbc
  ports — schematic change owed, no layout].
- Segments: binary PMOS W=uw·2^k (uw=2.05 µm), L=20 µm (long-L ratio
  accuracy at nA + λ), cascode L=1 µm gate=vbc, always on, NMOS
  steered to output diode A / dump diode B (bg068 pattern).
- Attenuation mirror 8:1 NMOS (W24L2 diode → W3L2 sink, cascoded,
  copied from bg068) into vref. Unit array ≈47 nA tt27 target,
  output LSB ≈5.9 nA ≈0.58 mV @27 °C.
- Standing source PMOS gate=pg W=standk·uw, standk=4.8 (centering
  iteration: standk=4.0 gave mid-code tt slope −11.3 µV/K [M,
  results/nominal090_standk4.json], attenuation-mirror drain-voltage
  ratio error; 4.8 centres tt mid-code slope to −0.17 µV/K [M]).
- nbc cascode bias diode stack fed by small pg mirror branch.
- Added Idd ≈3.5 µA tt27 (120.9 vs 117.3 µA 068 nominal) [M/E];
  area [E]: segment+standing gate area ≈ (63+4.8)·2.05·20 ≈2.8k µm²
  + cascodes/switches/mirrors ≈1.5k µm² + routing/dummies — order
  5–8k µm², layout gated, not a layout claim.
- Curvature generator Bcurv remains behavioral [B, 067 ratio-metric];
  const DAC bg068 transistor; trim register/OTP/level shifters not
  modelled.

### Nominal [M, results/nominal090.json, scripts/run090_nominal.py]
| corner | v27 mid-code V | mid slope 27–85 µV/K | slope LSB µV/K | LSB mV@27 | Idd27 µA |
|---|---|---|---|---|---|
| tt | 1.224013 | −0.17 | −2.076 | −0.581 | 120.9 |
| ss | 1.229804 | +24.21 | −2.083 | −0.581 | 100.5 |
| ff | 1.221130 | −14.62 | −2.065 | −0.580 | 151.1 |
- Slope LSB 2.07 µV/K vs 089 target 2.0 (6 bit, ±64 µV/K span):
  realised span ≈±65 µV/K about mid-code, corner-stable to ±0.5%
  (ratio-metric pg reference) [M]. Sign: code↑ ⇒ slope↓.
- Corner mid-code slopes ss +24.2 / ff −14.6 µV/K are inside trim
  range (nominal codes ≈44 / ≈25); tt centred ≈32 [E].
- Mid-code v27 offset +5…+14 mV absorbed by const DAC code [E].

## 2. Trim MC [M, scripts/run090_mc.py, results/mc090.json]
Bounded sets, stated: (A) mismatch-only tt/ss/ff n=12/corner
seeds 101–112, sw_stat_mismatch=1, sw_stat_global=0;
(B) global+mismatch tt n=20 seeds 201–220, sw_stat_global=1
(tt lib, so global not double-counted with ss/ff corner libs).
Closed-loop two-temp emulation per seed: untrimmed 27/85 °C,
per-seed actuator gains (const+16 @27, ptat+16 @85), integer code
solve V27=V85=1.216 (clamp const 0–255, ptat 0–63, saturation
counted), verify −40/27/85/105, one Newton correction iteration if
|err27/85|>0.35 mV. n=12/corner cannot prove >99% yield (Wilson);
this validates transistor actuator + global variation direction,
089 n=30/corner behavioral-actuator result remains the yield model.
| set | yield gate | max-err mean/max mV | box mean/max ppm/K | const codes | ptat codes | iter2 |
|---|---|---|---|---|---|---|
| mis tt n=12 | 12/12 | 0.232 / 0.457 | 1.11 / 3.28 | 135–205 | 27–38 | 1/12 |
| mis ss n=12 | 12/12 | 0.323 / 0.536 | 1.62 / 3.15 | 130–202 | 37–52 | 4/12 |
| mis ff n=12 | 12/12 | 0.317 / 0.439 | 1.73 / 3.15 | 141–205 | 19–29 | 4/12 |
| glob tt n=20 | 20/20 | 0.301 / 0.547 | 1.10 / 2.36 | 93–199 | 28–40 | 5/20 |
- No no-OP, no code saturation in 56 seeds; max-err ≤0.547 mV
  matches 089 behavioural-actuator model bound 0.54 mV [M vs E] —
  transistor PTAT DAC does not degrade trim. Margin to 1.824 mV
  gate ≥3.3× on worst seed.
- Actuator slope LSB per seed (gp85/T85 definition): mean
  1.924–1.947 µV/K, σ 0.059–0.074 µV/K (≈3.5% LSB σ) [M].
  Slope error σ at ±32-code excursion ≈32·0.07≈2.3 µV/K [E],
  inside 089 actuator budget σ≤4 µV/K. Closed-loop search absorbs
  per-die actuator gain anyway; residual is quantisation/shape.
- Global variation (sw_stat_global=1, first time on this BG):
  untrimmed offset σ 7.84 mV / slope σ 7.6 µV/K (tt, n=20) vs
  mismatch-only σ 5.34 mV / 6.3 µV/K (n=12 subset, small-n) [M];
  trim absorbs it 20/20. Idd-proxy one-temp path (089) still
  unproven under global — not tested here, two-temp stands.
- **Const-DAC range centring FAIL risk (new, retained)**: nominal
  untrimmed offset is now +8.0/+13.8/+5.1 mV tt/ss/ff (r2len578 +
  PTAT standing), const codes sit 130–205, not centred on 128.
  With 089 σ_off≈9.4–9.7 mV and code-255 correction limit
  −35.8 mV from mid-code, ss saturation probability ≈0.9% [E,
  Gaussian, mean +12.7 mV expected] — worse than 089 estimate
  0.088% because nominal offset shifted +7 mV. **Mandatory before
  freeze: recentre const DAC by ≈−10 mV** (standing-source/rreflen
  change, or 089 option 8-bit LSB≈0.35 mV recentered / 9-bit).
  No saturation in these 56 seeds does not retire this.
- PTAT code headroom: ss max 52/63, ff min 19/63 [M]; slope
  saturation margin ≈11 codes ≈23 µV/K ≈3σ_slope [E] — adequate.
- Tester resolution requirement from 089 unchanged (σ_meas
  ≲0.25 mV); trim register/OTP storage + test flow still owed.

### ff −40 °C OP collapse check [M]
Retained: ff −40 °C OP normal at Vdd 3.3/3.45/3.50 V
(vref 1.22210 V) and collapsed at 3.55/3.6 V (vref 0.6218 V),
same threshold as 089 without PTAT DAC — PTAT DAC neither causes
nor cures it. OP-solver degenerate point vs real startup failure
still distinguished only by tran (089 ramp settled; POR section
below finds a separate slow-ramp ff−40 startup failure in tran).
tt/ss −40/105 °C Vdd 3.0/3.6 V OP all normal, Δvref ≤0.32 mV
over Vdd except ss−40 (0.31 mV) [M] — ratio-metric DACs Vdd-stable.

### Chopped core (bounded) [M, scripts/run090_chop.py]
bg061_chop 100 kHz chopw=5u + both DACs, tran 200 µs, avg/ripple
150–200 µs, Cvref 47 pF load: tt27 nominal vref_avg 1.220612 V
ripple 0.33 mVpp; ss105 nominal 1.227364 V, 0.45 mVpp; tt27
mismatch seed101 1.214449 V, 0.60 mVpp; seed102 1.222766 V,
**2.98 mVpp ripple** — chop ripple is mismatch-dependent and can
reach ~3 mVpp at vref even with 47 pF [M]. n=2 mismatch seeds is
NOT chopped MC qualification: full chopped MC (n≥30/corner with
per-seed trim, ripple filtering/SC-notch interaction) remains owed.
Chopped vs unchopped offset-σ benefit unproven here.

## 3. POR candidate (NOT POR42) — scripts/run090_por.py
Baseline record retained: raw nb overshoot @1 µs ramp
332/407/375 mV typ/ss/ff vs L1 ≤50 mV gate = 6.6–8.1× FAIL
[M CHV26 via 089]; old-BG vref peak 2.32–2.73 V; bg061 diode-floor
vref peak ≤1.252 V worst tested [M 061/089]. Raw ≤50 mV gate is
retained honest — gating contains, does not cure.
Candidate schematic simulated here:
- bias_valid = vref window 1.156–1.276 V AND vdd>3.0 V [B comparator;
  crude reference + transistor comparator + FSM/counter not drawn]
  AND uninterrupted dwell ≈300 µs (1 µA into 182 pF to 1.65 V [B
  counter equivalent], 10× discharge reset on any excursion).
  Dwell sized from 089 dwell-vs-settle gap: accuracy settle
  193–300 µs vs L6 dwell 20 µs (1.2–15× short) — dwell must be
  max(20 µs, t_accuracy_settle − t_inband_entry); 300 µs candidate
  is the conservative end, cost is boot latency [E].
- Soft-start: valid → RC 200 kΩ/100 pF (τ=20 µs) → NMOS switch
  W100L1 connecting ibn to nb_gated diode-stack load; weak pulldown
  1 MΩ holds nb_gated safe while gated; weak bleeder diode stack on
  ibn keeps BG cascode output from floating to vdd while gated.
  ibp-side gating symmetric [P, not simulated].
- Decks: baseline (ibn direct to nb_ext load) vs candidate,
  tt27/ss−40/ff−40 × ramp 1/200 µs to 3.3 V, tran to 400/700 µs.
| deck | vref peak/final V | nb_raw over mV | nb_load over mV | t_inband µs | t_acc µs | t_valid µs | verr@valid mV |
|---|---|---|---|---|---|---|---|
| base tt27 r1 | 1.2241/1.2240 | 84.9 | 76.1 | 22.5 | 44.8 | – | – |
| base ss−40 r1 | 1.2283/1.2282 | 231.9 | 166.5 | 26.1 | 71.2 | – | – |
| base ff−40 r1 | 1.2221/1.2221 | 100.7 | 76.6 | 22.2 | 57.9 | – | – |
| base tt27 r200 | 1.2241/1.2240 | 0.0 | 0.0 | 181.9 | 178.9 | – | – |
| base ss−40 r200 | 1.2283/1.2282 | 1.4 | 0.1 | 182.2 | 189.2 | – | – |
| base ff−40 r50 | 1.2221/1.2221 | 1.6 | 0.0 | 46.2 | 64.0 | – | – |
| base ff−40 r100 | 0.1261/0.1259 FAIL start | 385.1 | 401.6 | never | – | – | – |
| base ff−40 r200 | 0.1124/0.1120 FAIL start | 272.7 | 326.8 | never | – | – | – |
| cand tt27 r1 | 1.2241/1.2240 | 137.5 | 0.0 gated | 22.8 | 45.0 | 323.6 | −0.077 |
| cand ss−40 r1 | 1.2283/1.2282 | 211.7 | 0.0 gated | 26.0 | 71.4 | 343.8 | +0.052 |
| cand ff−40 r1 | 1.2221/1.2221 | 136.1 | 0.0 gated | 22.2 | 44.2 | 323.3 | +0.052 |
| cand tt27 r200 | 1.2242/1.2240 | 0.0 | 0.0 gated | 181.9 | 178.4 | 482.6 | −0.056 |
| cand ss−40 r200 | 1.2283/1.2282 | 1.4 | 0.03 gated | 182.1 | 189.2 | 482.4 | +0.045 |
| cand ff−40 r200 | 0.1221/0.1218 FAIL start | 277.2 | 0.0 gated | never | – | never (fail-safe) | – |
- **nb overshoot with bg061 feed now measured** (owed since 089):
  1 µs ramp nb_load overshoot 76/167/77 mV tt/ss/ff, nb_raw
  (xbg.nb) 85/232/101 mV — improved vs CHV26 332–407 mV but
  **still >50 mV L1 gate, raw FAIL retained** (1.5–4.6×) [M].
  200 µs ramp overshoot ≈0 where BG starts [M].
- vref peak ≤1.2283 V, ≤0.13 mV over final in all starting decks
  [M] — diode-floor overshoot fix holds with both trim DACs;
  old-BG 2.32–2.73 V peak not reproduced.
- **Candidate containment works in-deck**: gated nb_load peak
  over final ≤0.04 mV all starting decks, bias_valid asserts
  t_inband+≈301–318 µs, vref err at valid ≤0.077 mV [M, B
  comparator/dwell]. This is containment, not cure of raw nb.
- **Dwell-vs-settle quantified**: L6 20 µs dwell would release at
  vref err −49.1 mV (ss−40 r1), −1.8/−2.0 mV (tt27/ff−40 r1) [M];
  300 µs dwell err ≤0.077 mV. Accuracy settle t_acc 44–71 µs
  (r1) / 178–189 µs (r200) [M]. Dwell 300 µs is conservative;
  optimisation to max(20 µs, t_acc−t_inband)+margin ≈80 µs (r1)
  is possible only with ramp-rate knowledge [E] — keep 300 µs
  candidate until POR42/owner decision.
- **NEW FAIL: ff−40 slow-ramp startup failure in tran** — ramp
  50 µs starts, 100/200 µs vref stuck ≈0.12 V (degenerate state,
  startup detector/clamp interaction [U root cause]) [M].
  Candidate bias_valid correctly never asserts (fail-safe) but
  chip never starts. This is separate from ff−40 high-Vdd OP
  collapse. Startup circuit redesign/root-cause owed before any
  POR qualification; slow supply ramp is a realistic meter case.
- First POR deck iteration had dwell-current sign + baseline
  nb_ext feed bugs; preserved as results/por090_v1_buggy.json,
  fixed and rerun (v2 above) — v1 numbers must not be cited.
- Fixed absolute nb window impossibility (448 mV corner spread of
  settled nb finals [089]) unchanged: candidate uses vref-window +
  dwell, not nb window [P retained].
- Still owed / owner-reserved: POR42 execution and owner fills
  (L3/L9/topology/acceptance), transistor window comparator with
  non-vref-derived crude reference, brownout comparator, dwell
  counter/FSM + RTL bias_valid gating conversions/relay/DLMS/cal,
  ibp-side switch, PVT/MC of candidate, package/supply impedance.

## Verdict
- **PTAT DAC: transistor actuator validated.** 6-bit slope LSB
  2.07 µV/K nominal, σ≈3.5% per seed, two-temp closed-loop trim
  56/56 seeds (mismatch 36 + global 20) max-err ≤0.547 mV,
  box ≤3.28 ppm/K [M]. Behavioural-actuator failure retired;
  BG block NOT closed (const-DAC recentring −10 mV mandatory,
  curvature generator still behavioural, pg/vbc port export,
  trim storage/test flow, chopped MC, larger-n MC for yield proof).
- **POR: candidate containment demonstrated, raw FAIL retained,
  POR42 not executed.** Gated nb ≤0.04 mV over final + 300 µs
  dwell err ≤0.077 mV [M/B]; raw nb 76–232 mV at 1 µs ramp still
  breaks ≤50 mV gate; ff−40 slow-ramp (≥100 µs) startup failure
  is a new blocking FAIL. Owner fills + POR42 decision still owed.
- Next in order: (1) const-DAC recentring + rerun MC subset;
  (2) ff−40 slow-ramp startup root-cause/fix; (3) transistor
  window comparator + crude ref + dwell FSM/RTL; (4) chopped MC
  n≥30/corner + ripple filter; (5) owner POR42 decision.
Production HOLD, BG not closed, nothing pushed, no layout.
