# Mission060 slice A — PGA SAR trim integration + Vcm ripple reduction

GF180MCU smart-meter SoC, production HOLD, T ≤ 105 °C, CM = 1.65 V
(≤1.70 V freeze), dedicated chopped PGA×8. ngspice-42 transistor-level.
Local only, **no push** (parent). Labels: VERIFIED = measured in these
decks; ESTIMATE = arithmetic; NOT_QUALIFIED = not proven here.

## Headline correction (VERIFIED) — m059 "5.4 mV PGA offset" is not offset

Mission059's simplified PGA (single ota_I, non-inverting Rin10k/Rf70k,
no in-loop buffer) was re-run DC at Vin = Vcm and Vin = Vcm+20 mV,
tt/ss/ff × −40/27/105 °C (`results_diag.json`):

- Vin = Vcm: Vout = 1.6500 V at every corner — **offset ≈ 0**.
- Vin = Vcm+20 mV: Vout = 1.761–1.772 V vs ideal 1.810 V, i.e.
  closed-loop gain **5.5–6.1, not 8** (inn settles 5.4 mV below inp).
- Mechanism: the 80 kΩ feedback network loads the single-stage OTA
  output (gm·(Rout‖80k) ≈ 14–25), collapsing loop gain. It is a
  signal-dependent gain error; **no offset trim DAC can fix it** —
  trimming to hit Vout at +20 mV would create ≈ −5.4 mV input offset
  at zero input. Mission059 §2 conclusion ("PGA must run with trim
  DAC engaged, untrimmed gain error 27 %") is therefore superseded:
  that deck topology must not be used; it is not the PGA of record.
- in14 core (mission047) in the same deck: gain ≈ 6.5 — same defect,
  smaller. Falsified as a fix.

The PGA of record is mission044/045: inverting R1=2k/Rf=16k,
Cfb47p, Cmid10p, pga_core (×2) + buf_core follower **inside** the
loop (buffer drives Rf), fchop 409.6 kHz. All trim work below is on
that PGA, moved from CM 1.45 V (044/045) to **CM 1.65 V**.

## 1. PGA at CM 1.65 V, trim DAC integration (VERIFIED, DC static phase)

Existing trim DAC (31 units, L/R/D steering, gen034c bias, ref PFET
m11 per mission046 LSB restore) injected at pga_core nd1c/nd2c
(downstream of branch chopper ⇒ DC trim of demodulated offset).

- Nominal offset at Vin=Vcm: **−1.6…+2.0 µV input-referred** over
  tt27/ss105/ff−40/ss−40/ff105. DC gain at +20 mV: **7.9997–7.9998**
  all corners. CM 1.65 V requal PASS (DC).
- Trim LSB (input-referred): 48.7 µV tt27, 49.2 ss105, 49.5 ff−40,
  **36.6 ss−40, 67.0 ff105** (trim-ref current tempco). Range
  ±1.51 mV tt27, min ±1.13 mV ss−40, ±2.08 mV ff105.
- Code sweep monotonic, linear (389 µV/code at output tt27).
  Sign: positive code (units→R, sink nd2c) decreases offset.
- A coarse ×8 trim variant (mirror out m1→m8, `trim_dac_coarse8`)
  was built for the m059 5.4 mV premise and is **not needed** for
  the real PGA; retained in blocks060.spice, not adopted.

## 2. SAR cal — measurement must be chopped-averaged (VERIFIED, critical)

Sign-only SAR binary search (≤6 decisions, mission046 sar_cal
concept; cf. SAR foreground current-DAC cal in [1][2]) with each
decision = one ngspice run:

- **Static-phase DC SAR (wrong measurement):** mismatch MC n=8 seeds
  101–108 tt27: untrimmed static offset mean +177 µV, σ 500 µV
  in-ref; SAR residual σ 14.3 µV, max 23.9 µV, codes −10…+20,
  gain 7.9998. Looks excellent — and is **invalid for production
  cal**: chopping already cancels most of that static offset.
  Chopped-tran check: seed103 untrimmed chopped offset −21 µV at
  output (−2.6 µV in-ref) vs static +960 µV in-ref; applying its
  static-SAR code (+20) drives chopped offset to **−7,936 µV out
  (−992 µV in-ref)**. Seed105: untrimmed chopped −287 µV in-ref,
  static code −10 → **+221 µV in-ref** (overshoot/sign flip).
  **FAIL retained: static/un-chopped SAR measurement falsified.**
- **Chopped-averaged SAR (correct):** decisions from 409.6 kHz tran
  period-averaged Vout at Vin=Vcm, seeds 103/105 — see
  `results_sartran.json` / CHECKPOINT.md for codes/residuals.
  Residual floor = ½ LSB ≈ 24 µV in-ref tt27 + measurement noise;
  level-2 digital fine subtraction (mission046) still required for
  <25 µV-class residual. ESTIMATE.
- Nominal chopped tran (code 0): offset out +60 µV tt27, +29 ss105,
  +85 ff−40 (4–11 µV in-ref); ripple 16.3–19.8 mVpp at zero input,
  46–64 mVpp at +20 mV; dynamic gain error retained (out avg error
  +3.73 mV tt27 / +2.00 ss105 / +5.78 ff−40 at +20 mV ⇒ gain
  ≈ −7.81/−7.90/−7.71) — matches mission045, **not** fixed by trim,
  needs gain cal / chop-timing work. FAIL retained.
- SAR RTL/FSM (mission047 sar_cal) not re-verified here; comparator/
  ADC sign-measurement path NOT_QUALIFIED. Cal averaging time vs
  measurement-noise budget: mission046 estimate stands (≥1 ms ⇒
  meas noise ≪ LSB). NOT_QUALIFIED here.

## 3. Vcm ripple 32–41 mVpp → split packet + Kelvin node (VERIFIED)

Deck = mission059 packet model exactly (2 pF cap, x toggled
Vcm↔2.05 V at 64 kHz, Q≈0.8 pC/edge, refgen059 Cc5p/Rz1k/pass m30/
isink100 µA, Riso200 Ω, Cdec20 pF), tran, last period pp.
Base reproduced: **31.9 mVpp tt27** (40.6 with Cc10p variant);
corners 27.9–34.7 mVpp. Avg error +0.33…+0.36 mV (buffer offset).

Mechanism: packet charge-sharing into Cdec (ΔV≈Q/Cdec≈40 mV class),
loop too slow to replace charge within an edge [3][4]. Fixes A/B:

| variant | dirty Vcm pp | clean-node pp | verdict |
|---|---|---|---|
| base | 31.9 mV | — | FAIL retained |
| split packet ×2 (1pF×2, stagger T/4) | 18.5 | — | helps |
| split ×4 (0.5pF×4, stagger T/8) | 10.2 | — | helps |
| split ×8 | 5.6 | — | helps, clocking cost |
| Kelvin Rk=5k (clean tap before Rk, decap on dirty) | 33.0 | 5.0 | helps clean only |
| **split×4 + Kelvin 5k** | **9.6** | **1.43** | **recommended** |
| split×4 + Kelvin 10k | 9.7 | 0.72 | dirty avg err ↑ |
| split×4 + Kelvin5k + strong buf (isink300µ/pass60) | 9.6 | 0.75 | +power |
| strong buffer alone | 23.6 | — | weak lever |
| Cdec 50 pF alone / +split×4 | 17.6 / 5.1 | — | area (EST. 25k µm² MIM) |
| comp cap 1–3 pF, both polarities | 32–96 | — | **FALSIFIED** |
| feedforward current pulse 0.8 pC (behavioural) | 32.1 | — | **FALSIFIED as drawn** |

Recommended (split×4 + Kelvin 5k) over corners ss105/ff−40/ss−40/
ff105: dirty **9.4–9.8 mVpp**, clean **1.23–1.62 mVpp**, clean avg
err +0.33…+0.36 mV, dirty avg err +0.60…+0.63 mV (Rk drop:
Iavg≈51 nA × 5 kΩ ≈ 0.26 mV, ESTIMATE matches). Use clean node for
PGA inp reference / Rin return; dirty node feeds SC packet loads.
Costs: 4-phase staggered packet clocking (integrator cap partition
must be real in ADC design, NOT_QUALIFIED), Rk 5 kΩ (small), no
extra decap area. Whether 1.4 mVpp clean / 9.6 mVpp dirty meets
system budget is NOT_QUALIFIED — no Vcm ripple spec exists yet;
in-loop demod/LPF rejection proof still owed. DAC-ref buffers
(Vdacp/Vdacn) packet test still owed (m059 retained).

## Retained FAILs / NOT_QUALIFIED

1. m059 simplified PGA topology gain collapse (5.5–6.1) — do not use.
2. Static-measurement SAR falsified (creates up to ~1 mV in-ref error).
3. PGA dynamic gain error −1.3…−3.6 % chopped (045 retained), ripple
   16–64 mVpp pre-LPF (045 LPF/SC disposition unchanged).
4. Vcm dirty-node ripple 9.4–9.8 mVpp even after fix; no spec to pass.
5. Comp-cap and FF-pulse charge compensation falsified in this deck.
6. NOT_QUALIFIED: SAR measurement path/RTL, trim MC at corners
   (tt27 n=8 static only + 2 chopped seeds), layout/DRC/LVS/PEX,
   noise/tran-noise, PSRR, startup/POR, packet model vs real ADC
   integrator, split-packet clock generation, decap MOS implementation.

## Files

blocks060.spice (provenance header), run060.py (diag/sweep/ripple),
run060b.py (real PGA DC/SAR/MC/tran), run060c.py (ripple combos),
run060d.py (comp-cap falsification, corners, tran validation),
run060e.py (chopped SAR), decks/, logs/, results/*.json.
Deck count ≈ 190 generated, all transistor-level ngspice runs.

## Sources (mechanism only, no circuit copied)

[1] SAR foreground offset/ripple cal with current DACs:
https://repository.tudelft.nl/file/File_8767341c-d5a3-4666-b96d-27873c6ea863
[2] SAR-assisted offset-calibrated chopper CFIA, Appl. Sci. 2025:
https://www.mdpi.com/2076-3417/15/16/9084
[3] Reference design for precision SAR ADCs (reservoir cap, dynamic
SC load, buffer output impedance): https://www.analog.com/en/resources/analog-dialogue/articles/precision-successive-approximation-adcs.html
[4] Reference buffer technique for SC circuits (charge per cycle,
buffer maintains average): https://patents.justia.com/patent/6054886
