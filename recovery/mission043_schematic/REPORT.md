# Mission043 — schematic slice (2026-12-24)

Candidate I_merge_GH tail24/L1 in8/L2 fold8/L6 ncasc6/L3 pmir6/L2 pcas8/L2,
Wunit10, diode3 ipb9 µA Itail≈70 µA, inb11.5 µA, CM1.65 V, Cl3 pF,
VDD tt3.3/ss3.0/ff3.6, −40..+105 °C, ngspice-42. Integrated decks/fixtures
identical to Mission042 (chop switches/clamps, trim DAC, gen034c, ideal OTA
bias currents + diode mirrors, Vref1.216 ideal) via run041→run040 import;
040/041/042 dirs unmodified. Production HOLD. No zip/push (parent).

Verdict summary: **NCASC bulk=vss is electrically cheap and recommended
(gain −4.9 dB ss105, PM +1.6°, noise/D nominal unchanged within ~10 µV);
NMOS-input mirrored core is the only tested 2.05 V option that passes
gain/settle at ss105/3.0 V (76.7 dB, 0.1% settle 290 ns) but output-cascode
margin is thin (17.8 mV, 46.8 mV resized) and it is a core-only screen, not
an integrated/trimmed/chopped design; naive complementary collapses
(KCL, gain −16.7 dB @2.05 V); SF level-shift fixes input CM but not output
headroom and adds unchopped flicker. BW-limited PGA×8: integrated-OTA PSD
as PGA gives SNDR20 est. 85.9 dB ss105 with LPF (marginal, before
kT/C/LPF/ADC noise); dedicated in24/Itail144 core screen gives 92.7 dB
core-only (optimistic bracket). 20 mV/SC-pin/settle/CMRR FAILs of the
as-is OTA are retained, not relaxed.** Room-cal trim MC PASS all families incl. tt (§4).

## 1) NCASC bulk=vss vs bulk=nd1c/nd2c (integrated decks, both rerun)

bulk=nd rerun reproduces Mission042 exactly (AC, cal, D nominal, noise),
validating the harness. 22 decks/variant (5 OP + 3 AC + 3 noise + 11 D), 0 bad.

| corner | gain dB nd→vss | UGB MHz nd→vss | PM° nd→vss |
|---|---|---|---|
| tt27 | 118.09→110.59 (−7.50) | 10.435→10.338 | 47.1→49.2 |
| ss105 | 112.19→107.28 (−4.91) | 8.457→8.360 | 38.9→40.5 |
| ff105 | 104.77→107.26 (+2.49) | 9.400→9.394 | 47.8→50.6 |

Preferred gates (gain≥80, UGB≥8, PM≥35) PASS all corners both bulks;
ss105 UGB margin 8.36 vs 8.0 is thin (post-layout PEX cost −3.7% in 042
would put ≈8.05, still ≥8). OP: IDD Δ≤0.3 µA, tail margin unchanged
(ss105 134.2→134.3 mV, ssm40 67.6→67.7), min core margin drops at
tt/ff (xmnf 370→287 tt27, 446→304 ff105; body effect on NCASC raises
nd-node voltage) but stays ≥287 mV; ss min is tail, unchanged.

Noise estimate (fnoicor=1 PSD + measured A(f), chopped folding, computed,
NOT tran-noise, kT/C excluded): essentially unchanged.
ss105 Sth 29.60→29.58 nV/√Hz, PSD@fchop 32.60→32.59, cont 0.719→0.719 µV,
sampled-instant 3.932→3.888 µV, aperture534 1.079→1.079 µV,
SNDR201 OTA-ref 91.16→91.26 dB, SNDR20 71.12→71.21 dB (FAIL retained).
tt27 sampled 3.008→2.977 µV; ff105 3.198→3.176 µV. SC-pin = ×4, FAIL retained.

D nominal: code0 ff105 −478.3→−464.4, ff−40 −299.7→−293.6,
ss105 −257.3→−266.0, ss−40 −176.4→−183.3, tt27 −316.4→−319.2 µV.
LSB ff 76.47→75.64, ss 85.41→85.10 µV/code; span ff 178.6→170.8,
ss 80.9→82.7 µV; nominal codes unchanged ff+5/ss+3; trimmed nominal
ff105 −95.1→−85.5, ff−40 −16.1→−12.1, ss105 −0.1→−10.0,
ss−40 −2.2→−9.9 µV. nd excursion ≤2.374 V ss−40, within VDD+0.3.
**Conclusion: adopt bulk=vss in schematic (matches layout substrate,
LVS-clean vs revised schematic except dummies); no DNWELL needed.
ff/ss hot-cal trim MC under bulk=vss was NOT rerun in 043 (CPU-bound
D decks; room-cal MC §4 is under bulk=vss) — still owed before adoption
if hot-cal is the production trim method.**

## 2) CM/settle 2.05 V at ss105/3.0 V — core-only screens

Core-only = I core without chop switches/clamps/trim/gen (bulk=vss),
ideal bias fixtures as integrated. Follower OP/AC/noise + slew
1.25→2.05 V. Core-only base CM1.65: gain105.25/UGB8.69/PM58.5
(integrated 107.28/8.36/40.5 bulk=vss — chop/clamp caps cost PM).
Not integrated evidence; ranking/feasibility only.

| variant @CM2.05 ss105 | Vos | gain/UGB/PM | min margin | slew 1%/0.1% | IDD |
|---|---|---|---|---|---|
| base PMOS | +1.055 mV | 37.0 dB/2.62 MHz/78.6° | xmpc2 −475 mV, tail −105 | 169 ns / FAIL (plateau −1.054 mV) | 0.113 mA |
| NMOS-input mirror | +0.008 mV | 76.7/13.67/37.0 | xmpc2 +17.8 mV, fold +136, tail +918 | 223 / 290 ns PASS | 0.124 mA |
| NMOS + pcasc12/L2 fold12 | +0.009 mV | 73.5/13.28/42.6 | xmpc2 +46.8, fold +336@1.65 | not run | — |
| naive complementary | +409 mV | −16.7 dB/—/— | xmnc2 −1301 mV | FAIL (err −409 mV) | 0.194 mA |
| NMOS-SF level-shift | +0.051 mV | 66.4/5.88/53.6 | xmpc2 −133 mV, tail +855 | 215 / 252 ns PASS | 0.153 mA |

- **NMOS-input mirrored FC** (tail24/L1, in8/L2 bulk=vss, fold8/L6 PMOS,
  pcasc6/L3, nmir6/L2, nccasc8/L2; same bias currents): CM1.25 gain108.6,
  CM1.65 107.7/UGB13.84/PM37.2, CM2.05 76.7 (output cascode xmpc2
  Vsd headroom at Vout2.05, margin 17.8 mV; branch 9.51 µA).
  ss−40 CM2.05 gain100.4/UGB19.4/PM34.6, min margin +143 mV — ss105 is
  the binding corner. Input gm 408 µS vs PMOS 224 µS; noise PSD@fchop
  18.1 vs base-core 24.3 nV/√Hz @CM1.65, PSD@100 Hz 699 vs 757
  (NMOS flicker not worse here at same WL in this model, fnoicor=1).
  Costs/risks: full redesign of chop/trim polarity, CMRR/PSRR, offset
  trim range, layout (NMOS input bulk=vss body effect included),
  low-CM limit untested below 1.25 V, PM 37° core-only will drop with
  chop/clamp caps (base core→integrated PM −18°; NMOS integrated PM
  could be ≈20–30°, NOT_QUALIFIED). Gain 76.7 <80 preferred at 2.05.
- **Naive complementary** (PMOS pair + NMOS pair into same fold/mirror):
  KCL forces ref branch 10.8→46.5 µA @CM1.65 (I_pcas=I_ncasc+I_nin,
  I_fold=I_pin+I_ncasc), gain 4.9 dB @1.65, −16.7 dB @2.05, Vos 409 mV.
  Rail-rail needs constant-gm/current-steering + resized fold/mirror —
  a new design, not a drop-in. FAIL as tested.
- **SF level-shift** (NMOS SF W20/L1 ×2, 20 µA/side): shift 1.126 V
  (body effect; OTA CM 0.924 V), tail margin restored (+855 mV),
  settle PASS, but xmpc2 −133 mV (output headroom at 2.05 V unchanged),
  gain 66.4 dB, +40 µA, and SF flicker is outside the chop loop:
  inoise PSD@100 Hz 2180 nV/√Hz vs base 757 @1.65 (unchopped, would
  dominate in-band noise) — FAIL for precision unless SF is chopped/
  auto-zeroed. Shift varies with CM (1.033 V @1.65) → CMRR/gain error.
- Base PMOS retained FAIL: CM ceiling ≈1.80 V ss (042), gain collapses
  to 37 dB @2.05, static Vos 1.06 mV core / 1.13 mV integrated.

Recommendation: if 2.05 V CM/settle is a hard spec, NMOS-input (or a
proper RR design) is the path, with pcasc resize + integrated
chop/trim/PM re-qualification as a new candidate; level-shift and naive
complementary are rejected on evidence above. If CM can be frozen
≤~1.70 V, keep PMOS I_merge_GH bulk=vss. Owner disposition still needed.

## 3) Dedicated BW-limited PGA×8 for 20 mV SNDR≥85 dB

Requirement: total input-ref noise ≤0.795 µVrms (10–500 Hz) for
20 mVpk/85 dB; flat PSD ≤35.9 nV/√Hz if PGA were the only source,
≤25.4 nV/√Hz at half-variance allocation. Architecture tested:
chopped PGA gain8 (β=1/9) → 1-pole BW-limit LPF → sampler Fs819.2 kHz.
Folding estimate from measured PSD/A(f) (fnoicor=1, computed, kT/C
excluded except arithmetic below).

Integrated I-core PSD/A as PGA (bulk=vss, chop+trim+clamps loading —
pessimistic bracket for a dedicated PGA):
ss105 no-LPF sampled 1.608 µV (78.9 dB FAIL); LPF100k 0.729 µV/85.75 dB,
50k 0.722/85.84, 20k 0.720/85.86, 10k 0.720/85.87 — **marginal estimate
PASS, only 0.86 dB margin before LPF noise, kT/C, ADC noise, ripple.**
tt27 LPF20k 0.502 µV/89.0 dB; ff105 0.538/88.4 dB. BW limiting is
mandatory (alias folding dominates without it, cf. 042); fc≥50 kHz
captures nearly all benefit (τ3.2 µs, 0.1% settle 22 µs, fchop atten
−18 dB @50k / −26 dB @20k) — prefer fc50–100 kHz over 10–20 kHz
unless chop-ripple/mux settling allows slower.

Dedicated core screens ss105 (core-only, no chop switches/trim/clamps —
optimistic bracket; β=1/9, LPF20k sampled / SNDR20):
pga0 I-core (in8, Itail72, 2710 µm² gate+bias, 0.338 mW): Sth20.1,
PSD@fchop24.3 nV/√Hz, 0.537 µV/88.4 dB (no-LPF 1.194 µV/81.5 FAIL).
pga1 in24/L2 Itail72 (3620 µm², 0.338 mW): Sth15.2, 16.7, 0.372/91.6.
pga2 in24/L2 Itail144 branch22 (5500 µm², 0.652 mW): Sth12.8, 14.8,
0.327/92.7 (tt27 0.269/94.4). pga3 in32/L3 Itail144 (6460 µm²):
Sth14.4, 15.6, 0.348/92.2 — worse than pga2 (gm loss), rejected.
Scaling integrated bracket by core PSD ratio pga2/pga0 (14.8/24.3)
gives ≈0.44 µV/≈90 dB ss105 — labelled scaling estimate, NOT a sim.
Real dedicated PGA (chop switches, no trim/clamps) should land between
0.33 and 0.72 µV; pga2-class sizing is the recommended starting point,
integrated chopped deck still owed.

Feedback network: resistive PGA on cascode output FAILS as drawn —
R1=5k/Rf40k gain5.56, R1=20k/Rf160k gain7.23 (not 8; Rout loading),
BW~5.2 MHz; needs buffer or cap feedback. R1 noise 10.2 nV/√Hz @5k,
20.4 @20k (378 K) also eats budget. Cap-feedback (pga2 core):
Cs8p/Cf1p gain7.91 @10 kHz, 7.996 @100 kHz but 2.42 @500 Hz with
Rdc100 MΩ (DC corner; needs pseudo-R≫1.6 GΩ or DC servo for 10 Hz band);
Cs16p/Cf2p 4.29 @500 Hz, 7.98 @10 kHz. SC PGA kT/C: Cs8p in-band
0.893 µV (OSR819) alone exceeds budget; Cs16p 0.631, Cs32p 0.446 µV —
SC PGA needs ≥32 pF-class Cs or CDS/correlated sampling, area-heavy.
CT cap-feedback + chop + LPF50–100k is the preferred architecture;
DC-servo/pseudo-R, chop ripple, LPF noise/area, ADC referral freeze
(SC-pin ×4 vs OTA-ref) remain open. SNDR85 at 20 mV is NOT qualified
by these estimates alone.

## 4) Trim MC bulk=vss — tt + room-trim transfer (VERIFIED PASS, screen n=11)

Method: code selected per seed from code0 D at 27 °C process corner
(ff27/ss27/tt27) with nominal room LSB and target=−span_nominal/2
(ff −85.4, ss −41.3, tt −52.0 µV; tt span 104.1 µV nominal
tt105 −373.7 / tt−40 −269.6 µV), same code applied hot+cold.
Room LSB: ff27 68.11, ss27 69.79, tt27 71.04 µV/code (tt105 76.67) —
10–18% below hot LSB; using hot LSB at room would mis-trim ~1 code.
Gate |mean|+3σ≤500 µV and max|D|≤500 µV. No code clipping.
111 D decks (33/family) + 8 nominal + 4 OP, 0 bad. All bulk=vss.

| family (room-cal) | code0 mean/σ µV | trim hot mean/σ/screen/max | trim cold mean/σ/screen/max |
|---|---|---|---|
| ff (cal ff27) | −359.0/251.3 FAIL | ff105 −148.1/40.5/**269.5**/228.0 PASS | ff−40 −50.1/52.7/**208.3**/133.7 PASS |
| ss (cal ss27) | −199.0/273.7 FAIL | ss105 −43.5/89.0/**310.4**/198.8 PASS | ss−40 −22.4/47.9/**166.2**/90.0 PASS |
| tt (cal tt27) | −298.3/257.6 FAIL | tt105 −81.0/24.2/**153.7**/132.0 PASS | tt−40 −35.5/58.7/**211.7**/144.0 PASS |

Codes ff −2..10, ss −4..9, tt −2..9 (seeds101–111 in results.json).
nd excursion max 1.864 ff / 2.380 ss / 2.134 tt V, min −0.022 V,
within VDD+0.3. Untrimmed FAIL retained all families.
Room-cal vs 042 hot-cal (bulk=nd): hot screen worse (ff 269.5 vs 150.1,
ss 310.4 vs 100.0; mean shift ff −148 vs −93 µV, σ 40.5/89.0 vs
19.0/23.1 — span/LSB temperature transfer), cold screen better
(ff 208.3 vs 246.1, ss 166.2 vs 319.7). Worst room-cal screen
ss105 310.4 µV = 62% of gate. **Room-temperature trim transfer is
qualified at screen level (n=11, not yield); production trim at 27 °C
is viable without hot calibration.** tt family now covered.
NOT_QUALIFIED: yield/production σ (n=11), ff/ss hot-cal MC under
bulk=vss (not rerun, CPU-bound), trim DAC/gen real bias (ideal
fixtures), layout/PEX.

## Retained FAIL / NOT_QUALIFIED
FAIL (as-is PMOS OTA): 20 mV SNDR both referrals (71.2 dB OTA-ref
ss105 bulk=vss), SC-pin 201 mV, ss 0.1% settle to 2.05 V, CMRR-DC ss
full-range (042, not rerun), PSRR@fchop (042, not rerun), untrimmed D
all families, naive complementary, SF level-shift (flicker/headroom),
resistive PGA gain, SC PGA kT/C at Cs≤16 pF, PGA no-LPF alias.
NOT_QUALIFIED: NMOS-input integrated chop/trim/PM/CMRR, PGA integrated
chopped deck + DC servo + LPF noise, tran-noise/aperture noise, kT/C
in folding estimate, real bias/Vref, post-layout D/MC/noise, yield.

## Files
run043.py (resumable cache; phases phase1/2/2b/3/3b/4), results.json
(combined) + results_phase*.json, REPORT.md, run043_phase*.log;
bulk_nd/ bulk_vss/ cm205/ pga/ each decks/+logs/ (195 decks, 195 logs,
0 bad). raw/ deleted, regenerable: `python3 run043.py` (D decks are
CPU-heavy under shared load). No zip/push (parent).
