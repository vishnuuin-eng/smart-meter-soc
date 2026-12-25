# Mission 067 Slice A — Differential CGA redesign + crosstalk alpha proof

2026-12-25. **Verdict: FAIL vs slot gates and alpha gate. Production HOLD.
Not pushed, not zipped.** Differential redesign removes the 066 single-ended
injection floor (zero-input error exactly 0 µV matched, all corners) and cuts
slot errors ~10–30× vs 066, but AZ-unity ringing memory keeps slot error at
0.15–4.4 mV (best variant) and crosstalk alpha at 5.6e-3…1.9e-2, i.e.
~2,500–8,600× above the 2.2e-6 gate and worse than the 065 single-ended
alpha 0.0027 at ss/ff. Alpha sign flips with corner, so fixed digital
calibration cannot close it either.

## Setup (transistor ngspice-42, GF180, bias049 from blocks060.spice)
- Mux slot 407 ns, CM 1.65 V, differential channels V(+100 mV, gain1) /
  I(+10 mV, gain8) / N(+1 mV, gain8), ideal out diff −100/−80/−8 mV.
  VIN decks: 12 warmup + 6 measured slots, err at slot+395 ns on ADC caps
  (also 150/200/295 ns in CSV). Gates as 066: V |err| < 100 µV, I/N < 500 µV.
- Gm1: fully differential folded cascode (PMOS in, tail m24, NMOS fold m8/L6
  on pb_fold, NMOS cascode m6/L3 nb_cascn, PMOS cascode load m5 fixed +
  m1 CMFB aux, fixed cascode-bias diode stack, ideal 10 µA stack sinks —
  bias-gen simplification flagged). Weak CMFB: sense resistors 100 kΩ/side
  from the low-Z buffer outputs, ~1/10 sense attenuation, NMOS pair +
  diode PMOS loads, actuating aux pload only (see root causes).
- Gm2: class-AB source-follower pair per side (066 buffer, out m16) inside
  the loop (Cf/AZ/PQ/sample from bufout). This is Gm1 + class-AB Gm2 with
  Gm2 gain ≈1, not a gain stage — flagged, see next steps.
- Split-cap CMS: Cf = 2×(2Cf) series per side, midpoint to vcm during AZ
  only; inn never shorted to vcm (no 066 CMS/AZ fight). Bottom-plate:
  AZ-early (inn unity + CMS mid) 0–88 ns opens first, AZ (cinL/cinBr
  discharge to vcm) 0–100, gain8 connect cinBr–inn only at amp start
  102 ns (dump cinBr–vcm held through amp for V), amp 102–400,
  PQ 102–290, sample 300–400. TG Wn4/Wp8 L0.5, no dummy switches.
- Caps: Cin1=Cf, Cin2=7Cf per side. Main variant Cf 0.5 pF / Cin 4 pF
  (β=1/9), Cadc 2 pF/side. Rcf 1 kΩ series in Cf path (damping).
- Crosstalk decks (tight tol reltol 3e-5, vntol 1e-8, max step 0.5 ns):
  [prev, N]×4, prev = V ±100 mV gain1 / I ±10 mV gain8 / zero gain1;
  alpha_V = (errN(prev V+) − errN(prev V−))/200 mV,
  alpha_I = (errN(prev I+) − errN(prev I−))/160 mV. Gate alpha < 2.2e-6
  (064/066 decision: <0.4 µVrms on 20 mV ch with 181 mV step).
- Zero decks [Z gain8, Z gain1]×4 = injection/offset floor.
- Corners tt27 / ss105 / ff−40 (max 105 °C). 58 matrix decks in
  results067.json/csv; ~67 additional dbg_* ablation decks/logs preserved.

## Variants
| Variant | Change |
|---|---|
| v1_nobuf_cf2_in8L2 | no Gm2, Cf2/Cin16, input m8/L2 (diff control) |
| v2_buf_cf05_in4L1_rcf1k | main: Gm2 SF, Cf0.5/Cin4, input m4/L1, Rcf1k |
| v3_…_mism | v2 + p-side Cin×1.01, Cf×0.99, TG Wn×1.05 |
| v4_…_cadc20 | v2 with Cadc 20 pF/side |
| v5_…_caz1 | v2 + 1 pF switched cap at Gm1 out during AZ only |
| v6_buf_cf05_in8L2 | Gm2 SF, Cf0.5, input m8/L2, no Rcf (first attempt) |

## VIN slot error µV [V I N V I N] at +395 ns (gates 100/500/500)
| Variant | tt27 | ss105 | ff−40 | Idd tt |
|---|---|---|---|---|
| v1 nobuf cf2 | 8223, 73762, 8214, 8218, 73767, 8216 | 10873, 137360, 24193, … | 6720, 33030, 2556, … | 166 µA |
| **v2 main** | **167, 684, −453, 147, 405, −670** | 241, 4195, 10, 254, 4409, 224 | 305, 3075, 1229, 289, 2888, 1098 | 288 µA |
| v3 mismatch | −198, −984, −1400, −217, −1283, −1658 | 116, 671, −2826, … | −145, 3792, 2601, … | 288 µA |
| v4 Cadc20 | 164, 488, −377, 144, 208, −616 | 499, 5107, 622, … | 297, 3019, 1204, … | 288 µA |
| v5 caz1 | 217, 1368, 0, 211, 1347, 5 | 300, 5141, 848, … | 221, 1458, 170, 208, 1401, 158 | 288 µA |
| v6 in8L2 | 12, 19022, 9614, 54, 17851, 9043 | −4584, −14532, −18262, … | 93, −3159, −2166, 371, −49, 941 | 288 µA |

**PASS/FAIL: 15/108 measured VIN slots pass; no variant/corner passes all
channels.** (066 single-ended: 0/126, errors to tens of mV.) Best tt slots
are ~1.5–4× over gate; ss105 I-channel +4.2/+4.4 mV is the worst main-variant
slot. ADC CM: tt 1.611, ss 1.508, ff 1.712 V (weak-CMFB offset −142…+62 mV,
flagged). Power v2 ≈0.95 mW tt (288 µA) vs 066 nobuf 0.41 / bufin 0.78 mW
single-ended. Cadc 20 pF ≈ Cadc 2 pF at tt/ff, worse at ss — buffer drive
is not the limiter, consistent with 066.

## Crosstalk alpha (gate < 2.2e-6) — FAIL all corners/variants
| Variant/corner | errN prev V+ / V− / I+ / I− / Z (µV) | alpha_V | alpha_I |
|---|---|---|---|
| v2 tt27 | −408 / +718 / −185 / +495 / +155 | −5.63e-3 | −4.25e-3 |
| v2 ss105 | +2099 / −1695 / −295 / +698 / +203 | +1.90e-2 | −6.21e-3 |
| v2 ff−40 | +1872 / −1585 / +1320 / −1032 / +144 | +1.73e-2 | +1.47e-2 |
| v3 mism tt | −1322 / +290 / −1064 / −20 / −504 | −8.06e-3 | −6.53e-3 |
| v3 mism ss | −656 / −4726 / −3087 / −2557 / −2701 | +2.04e-2 | −3.31e-3 |
| v3 mism ff | +3369 / −181 / +2780 / +372 / +1595 | +1.78e-2 | +1.50e-2 |

Numerical floor check (tt v2): loose-tol alpha_V −6.02e-3, 1 ns-step
−4.98e-3 vs tight −5.63e-3 — alpha is circuit memory, not solver noise
(but ~±10% numerical spread at these ringing residuals; sub-µV alpha
proof would need the tight deck and a damped loop first).

## Injection / offset floor (zero input)
- v2 matched: **0 µV at both gains, all corners** — differential switch
  injection/clock feedthrough cancels as designed; the 066 mV-scale
  single-ended injection floor is gone (nominal matched sim).
- v3 1% cap mismatch: Z8/Z1 err tt −620/+677, ss −2945/+875,
  ff +1496/+570 µV — mismatch, not nominal injection, sets the floor;
  cap matching / common-centroid + background offset cal are mandatory.

## Root causes (measured, waveform-checked)
1. **AZ-unity ringing memory is the alpha mechanism.** Waveform (tt v2,
   N slot after I): AZ diff ringing ~25 MHz, bufd +33.5 mV @+23 ns →
   −12.7 @+43 → +2.7 @+63 → −0.8 mV at amp start; split-Cf midpoint
   residual cfMd ≈ −0.96 mV at amp start is stored charge that offsets
   the amp phase (N settles −9.03 vs −8 mV ideal in dbg deck). Residual
   ≈0.5–2% of prev step ⇒ alpha 5e-3…2e-2, sign set by ringing phase
   at AZ end ⇒ sign flips tt vs ss/ff. Longer AZ (140/160/200 ns) and
   switched AZ cap caz1 trade N vs I error, do not close either.
2. **Amp settling τ ~80–100 ns at gain8** (err295→err395 decay, ss I
   +6337→+4195 µV): β=1/9 with SF Gm2 (gain≈1) does not raise loop
   bandwidth; bias kscale 1.5–3× and buffer bias 2× made errors/CM
   worse (ringing/CMFB range), not better.
3. **Input gate parasitic vs Cf:** input m8/L2 (gate ≈0.56 pF/side vs
   Cf 0.5 pF) gave I/N +19.0/+9.6 mV tt; m4/L1 (same W/L, ¼ gate area)
   gave dbg [144, 250, −718] µV. Flicker/mismatch cost of small input
   not measured here — flagged trade.
4. **CMFB design traps (all measured):** full-gain mirror CMFB oscillates
   rail-rail (period ~4 µs standalone); sense resistors on Gm1 outputs
   kill Aol (100 kΩ/side ⇒ Aol 27; 5 MΩ ⇒ 1336, sense-R limited);
   cascode-bias stack top gate tracking pb_cmfb starves branch current
   at the stack sink value (out CM stuck 0.67 V). Shipped weak CMFB
   (sense at buffer out, 1/10 attenuation, diode-load amp, aux pload
   m1/6) is stable all corners but CM offset −142…+62 mV.
5. **No-buffer control v1 fails by gain/settling** (I err +74 mV tt,
   +137 mV ss): Gm1 alone into Cf/Cadc + sense-R load is not viable;
   Gm2 inside loop is required, but SF Gm2 is insufficient (above).

## Ablations preserved (dbg_* decks/logs, tt, 9-slot VIN unless noted)
Input m2/L0.5 [−26,−987,−1624], m3/L0.75 [55,−437,−1238], m6/L1.5
[399,4209,2119]; buf m4/m8/bm24, Cl 0.15–1 pF, Cf 0.75/1 pF, TG Wn2/Wn8,
aze_end 70/98, AZ 80/120/140/160/200 ns, Rcf 0/1k/1.5k/3k/10k,
Raz 1k/3k (bad), caz 0.5/1/2 pF, ks 1.5/2/3, bb2, s=2 — none passes
all channels; error sensitivity is ringing-phase dominated, not monotonic.
Best dbg point rcf1k [109,−99,−1035] µV does not repeat at 12-slot warmup
(matrix v2 tt [167,684,−453,…]) — do not cherry-pick it.

## Next slice (in order)
1. **Proper two-stage Gm1 + class-AB CS Gm2 with Miller compensation**
   designed for both β=1 (AZ) and β=1/9 (amp) phase margin (AC loop
   analysis first), CMFB sensing bufout with sign-correct actuation
   (fold aux for inverting Gm2). Target: AZ ringing decay τ ≪ 20 ns
   and amp τ < 40 ns, or alpha cannot approach 2.2e-6 in-slot.
2. **Break memory structurally:** per-channel state caps / ping-pong Cf
   (Wang CMS done fully) so prev-slot charge never enters the next
   channel's Cf; re-measure alpha with the same ±prev protocol.
3. Cap/input matching plan + background per-(prev,channel) offset cal
   only after alpha is stable in sign/magnitude across corners
   (currently sign-flips — cal would need continuous tracking).
4. CM accuracy: stronger but compensated CMFB or AZ CM reset sizing;
   ADC CM tolerance freeze needed from owner/system.
5. Noise (kT/C at Cin4p/Cf0.5p, input m4/L1 flicker) and MC mismatch
   not run — required before any SNDR/adoption claim.

## Files
- `scripts/run067.py` (matrix + alpha + numfloor, Pool(3); arg = name filter)
- `decks/*.spice` (125: 58 matrix + dbg ablations), `results/*.log` (122)
- `results/results067.json`, `results/results067.csv`,
  `results/run067_matrix.log`
No push. No zip. Production HOLD; no spec weakened.
