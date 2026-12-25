# Mission 065 — Owner-uploaded papers applied to GF180 smart meter

2026-12-25. Production HOLD, CONDITIONAL_PASS (evidence gained, no block
closed). Papers read locally, **not republished**; techniques re-implemented
in our decks/scripts. Gates unchanged: SNDR ≥85 dB @20 mVpk preserved,
−40…105 °C, CM ≤1.70 V, Fs 819.2 kHz/ch, mux slot 407 ns (2.4576 MHz).

## Papers identified
1. **Danesh et al., ISSCC 2019 §10.1** — Energy measurement front-end with
   in-situ background accuracy monitoring incl. sensors (ADI). 0.18 µm,
   11.48 mm², 3000:1 to 0.1%, 10000:1 to 0.25%, LNA 7.8 nV/√Hz @50 Hz,
   1.2 mA/2.5 V, chopped 96 kHz current-feedback IA, inputs ~150 mV below
   GND, SC V-to-I (2×7 pF, 2 MHz, 15 µA), chopped 500 kHz substrate-PNP BG
   with curvature correction [their ref 2 = Ge], stimuli 16 mA pk / 150 mV pk.
2. **Wang et al., ISSCC 2017 §5.7** — Capacitive-gain amplifier, CMS
   (common-mode sampling), PQ precharge + dynamic filtering driving SC ADC.
   0.18 µm, 0.53 mm², 19 nV/√Hz, 75 µA, offset 1.8 µV typ, drift 40 nV/°C,
   gain drift 0.3 ppm/°C, drives ADC caps at 256 kHz.
3. **Ge et al., JSSC 2011** — Single-trim CMOS BG, 0.15% (3σ) −40…125 °C,
   55 µA/1.8 V, 0.12 mm²/0.16 µm: chopping (200 kHz) kills non-PTAT offset,
   curvature correction kills non-PTAT Vbe term, residual PTAT removed by
   one room-temp trim; SC notch filter (fs=fchop/2, synchronous) removes
   chop ripple; box drift 4.7 ppm/°C corrected vs 16.4 uncorrected.

Note chain: Danesh ref[2]=Ge BG, ref[4]=Wang CGA — one ADI signal-chain
family. That validates our direction (chopped BG + capacitive gain + SC ADC)
and gives the missing pieces: CMS/PQ for mux settling, in-loop notch for BG
ripple, CbM stimuli as a *future* differentiator (not Class-1 requirement).

## Sims run (ngspice-42 GF180, decks/ + results/ngspice065.json)
CGA = Cin 16 pF / Cf 2 pF gain −8, ota_I, TG switches W16/32 (W2/4 failed:
Ron vs 16 pF in 100 ns AZ — preserved in logs), AZ unity + optional CMS
(inn→Vcm in AZ) + PQ (ADC cap precharged to out) + DF (4 pF dynamic filter).
Mux sequence V/I/N = +100/+10/+1 mV, 12 warmup slots, err at slot end vs ideal.

| Variant (tt27, Cadc 20 pF) | err µV [100,10,1,100,10,1 mV] |
|---|---|
| base | 615189, −59415, −90397, 571536, −91319, −113142 |
| CMS | 731707, 3835, −56444, 589763, −106807, −142399 |
| PQ | 572086, 238589, −72526, 607326, 219057, −60105 |
| **CMS+PQ** | 570351, 54447, **2143**, 570297, 54451, **2146** |
| CMS+PQ+DF | 602193, 34844, −2305, 601359, 34759, −2311 |

ss105/ff−40 same pattern (CMS+PQ 1 mV err 3613/742 µV). Cadc 2 pF:
CMS+PQ tt err 138386/4788/−9073 µV; DF hurts with 2 pF (318553/−60134).
Scaled inputs (10/1/0.1 mV, Cadc 2 pF): CMS+PQ err ~4.8/−9.1/−10.5 mV —
**big-switch charge injection systematic ~9 mV dominates small channels**;
base is better there (20.8/−0.08/−0.39 mV). 

**Verdicts:** (1) CMS+PQ removes mux memory/CM error on small channel
(90 mV→2.1 mV @20 pF) — adopt concept. (2) Large-step (100 mV×8=800 mV out)
slew FAILS in 407 ns slot in every variant (err ~570 mV @20 pF, 138 mV
@2 pF tt) — our single-stage OTA is not Wang's Gm1+class-AB Gm2. Fixes:
per-channel gain programming (V channel gain ~1, not 8), class-AB PQ buffer,
or longer V slot. (3) Injection: need dummy switches / smaller TG + longer
AZ trade, not yet done. (4) DF only helps with large bucket cap.

OTA CM follower sweep: tt out err at Vin −0.15/0.05/0.25 V = +224/+48/+3 mV;
ss105 +242/+65/+4 mV; clean ≥0.45 V. **Our PMOS OTA cannot do Danesh
below-GND shunt input** — CM ≤1.70 V freeze with shunt lifted to ~1.65 V
remains required, or Danesh current-feedback input stage is a redesign.
CM=0.2 CGA test confirms: err 74–690 mV, CMS helps small ch only.

BG notch: open-loop two-path SC averaging (TG W2/4, 2 pF) **FAILS**:
ripple 1000 µVpp direct → 7411 µVpp, avg shift −3.7 mV (injection +
charge sharing). Ge notch works *inside* the servo loop (injection
suppressed by loop gain) — do not copy as output filter. Behavioral
synchronous averaging: 1% cap mismatch → −46 dB ripple, 5% → −32 dB.
Next: in-loop synchronous integrator in bg061 chopped version.

Ge single-trim applied to bg061 TC data (analysis065.json): quadratic
coeff −0.397…−0.399 µV/K² all corners (consistent curvature, correctable),
curvature span 0.85–1.80 mV; single PTAT trim @25 °C residual max err
tt 2.57 / ss 2.14 / ff 3.09 mV, box 12.1–17.5 ppm/K — already inside
25 ppm/K gate, **not** Ge 0.15% (1.8 mV) over −40…105 without curvature
correction + chop-offset removal. Trim range from Mission 063 MC
σ11.44 mV still dominates: single-trim *architecture* adopt, curvature
current-ratio correction is the next BG slice.

## Danesh CbM (python, analysis065.json)
Lock-in gain estimation, load 14 mVpk + stimulus 2.24 µVpk, noise 0.8 µVrms:
stimulus at exactly 50 Hz = unidentifiable (load swamps, as expected);
47 Hz/10 s gain err +0.031%, 53 Hz/10 s −0.003%, 47 Hz/2 s −0.39%.
So background monitoring to ~0.1% needs ~10 s averaging + offset stimulus
freq — feasible in firmware, no metrology interruption. DR: ratio
100 A/16 mA = 75.9 dB + 0.1% extraction (60 dB) ≈ Danesh 138 dB claim.
SC V-to-I: 15 µA from 2×7 pF/2 MHz ⇒ V≈0.54 V; at our 819.2 kHz/1.2 V
need C≈15.3 pF for 15 µA — stimulus driver is a real block (~40k µm² est),
defer until AFE fits; firmware lock-in + phase comp reuse mux DSP.

## Area update (ESTIMATE)
064 mux+cap-share 249,926 + CMS 3k + PQ class-AB buffer 15k + BG in-loop
notch 5k = **272,926 µm²** (fits 330k, 57k margin); + CbM driver 40k =
312,926 (still fits, thin). No measured layout claim.

## Retained FAILs / next
Large-step slew, injection offset, below-GND CM, open-loop notch, BG
0.15% without curvature, flicker fnoicor=1, 20 mV SNDR, tran-noise,
POR42, sensor/referral freezes. Next slices: (1) per-channel gain +
class-AB PQ buffer + dummy-switch CGA rerun; (2) BG curvature correction
+ in-loop notch; (3) CbM firmware lock-in prototype (offline).
Owner decision still: mux single-chain approve? (064) — papers strengthen
mux+CGA path, do not remove simultaneous-sampling semantics change.
