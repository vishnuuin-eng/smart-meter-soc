# Mission094-C — Int2 gain/swing freeze (comparator interface)
2026-12-26. GF180 3.3 V, schematic only, layout gated, NO push, production
HOLD, gates ≤105 °C, none relaxed. Input: mission093_comp_noise/REPORT.md
(comparator cmfb_half+b1p: Vos σ0.584–0.610 mV transistor, ~0.71 mV with
σR=0.5 % scenario, 3σ≈2.12 mV; decision noise σ≈24–27 µV f1; kick MC max
CM 0.176 mV / diff 0.115 mV; Vid ±50 mV preamp CM collapse 1.54 V tt /
1.41 V ff−40, recovery 1.3–2.0 µs). Evidence: `scripts/behav094.py` →
`results/behav094.json` (physical-loop behavioural, 3 seeds/case);
`scripts/tran094.py` → `results/tran094.json` (63 ngspice-42 decks:
44 Int2 SC + 19 comparator-sequence). Labels [M] deck, [E] model/arithmetic,
[U] unqualified. Failures retired: 0 fully qualified.

## FROZEN (schematic candidate, conditional below)
- **State scaling k=0.25: a2=b2=0.0625, Cs2=Cd2=0.25 pF, Cf2=4 pF**
  (ratio frozen; unit-cap partition/matching [U]).
- Int2 output swing at comparator (single-ended vs Vcm=1.65 V) [E]:
  ADC pk 160 mV (=20 mV×PGA8): rms 15.7, p99|Vid| 34.7, max 44.2 mV;
  201 mV: rms 16.6, p99 37.7, max 52.3 mV, frac|Vid|>50 mV 0.01 %;
  320 mV overrange: rms 22.6, p99 55.0, max 99.5 mV, frac>50 mV 2.0 %.
  Freeze bound: **p99|Vid| ≤40 mV and max ≤55 mV for ADC pk ≤201 mV.**
- Latch resolve window **≥150 ns** at regulated ~3.3 V analog supply
  (condition, §4 — ss105@3.0 V fails at every k).
- Per-cycle coefficient product PGA8·a1(0.5)·a2(0.0625)=0.25; swing gain
  x2rms/u_rms=0.14 at 160 mV pk. This is a swing freeze, **not** Gint≥16
  (093 referral retired, §1).

## 1. Why 093 "Gint ≥16" does not freeze Int2 [E]
093 referred decision noise as unshaped in-band input noise:
27 µV/(8·Gint)=0.84/0.21/0.05 µV at Gint=4/16/64. That omits both OSR
band-limiting (×√(1000/819200)=0.035) and 2nd-order NTF shaping of
quantizer-referred errors (in-band rms factor ~2.3e-7 for white
quantizer noise, order-of-magnitude [E]). It is also physically
unattainable as state scaling: k=16 would need x2 rms ~1.0 V.
Direct injection into the physical loop (MOD2/sd_mod2 coefficients
x1+=0.5(u−0.4y), x2+=0.25k(x1prev−0.4y), DAC ±400 mV, fs 819.2 kHz;
note 086 sd_model coefficients/normalisation differ — absolute SNDR
not comparable, deltas only [U]) settles it:

| amp160, median SNDR500 dB (quant ceiling 115.06) | k=0.0625 | 0.125 | **0.25** | 0.5 | 1.0 |
|---|---:|---:|---:|---:|---:|
| ideal | 115.06 | 115.06 | 115.06 | 115.06 | 115.06 |
| Vos 3σ 2.12 mV | 115.16 | 115.21 | 115.07 | 115.20 | 115.15 |
| noise σ27 µV | 115.03 | 115.06 | 115.06 | 115.05 | 115.05 |
| kick 0.176 mV/cycle | 115.15 | 115.20 | 115.17 | 115.25 | 115.34 |
| all-3σ combined | 115.40 | 115.25 | **115.05** | 115.19 | 115.35 |
| stress: Vos 10 mV / noise 600 µV / kick 1 mV | ≤115.20 | ≤115.25 | ≤115.34 | ≤115.24 | ≤115.27 |

amp201 all-3σ k=0.25: 115.25 vs 115.28 ideal. DC density error
0 ppm (resolution 3.8 ppm) at DC 0/100/200/320 mV, all k, Vos3σ and
all-3σ — offset shifts x2 mean by ≈Vos (2.13 mV measured in-model),
not output density. **Comparator noise/offset/kick in-band contribution
is negligible vs the 093 system estimate 0.654 µV / 86.70 dB at any
k≥0.0625; swing is frozen by overdrive/headroom margin, not SNDR.**
Decision-error probability Q(|Vid|/27 µV) is <3e-7 for |Vid|>135 µV;
near-zero Vid sign flips are loop-corrected (above).

## 2. Swing margins at frozen k=0.25 [E on 093 M]
vs p99|Vid|=34.7 mV (amp160): Vos σ0.71 mV =2.0 %, 3σ=6.1 %;
noise σ27 µV=0.08 % (6σ=0.47 %); kick CM 0.176 mV=0.51 %,
diff 0.115 mV=0.33 %. Required-swing check: Vos3σ≤5 % of p99 needs
p99≥42 mV (k≈0.3); ≤10 % needs ≥21 mV — k=0.25 sits between, with
behavioural proof (§1) that the % criterion is conservative.
Rejected: k=1 (as-built Cf2=1 pF): p99 139/151/220 mV at
160/201/320 mV pk, |Vid|>50 mV on 49/51/62 % of cycles — preamp in
routine saturation; k=0.5: p99 69/75/110 mV, >50 mV 10/13/29 %;
k=0.125: p99 17/19/28 mV, Vos3σ=12 % of p99, x2 mean shift 27 % of
rms, Cf2=8 pF area, no SNDR benefit; k=0.0625 worse on all ratios.

## 3. Int2 transistor corners [M]
SC deck (ota_fc_v3+bias_gen, 086 family — **not** FC-mid milestone OTA
[U]; ideal switches ron20, CL=1 pF, Cs=Cd=0.25 pF, Cf=1/k pF;
step=a2·[(vx1−Vcm)+(vdac−Vcm)], decision sample phi2+425 ns):
- Cf2=4 pF (frozen) step error, sum ±800 mV (step ±50 mV):
  tt27 −0.014/−0.014 %, ss105 −0.125/+0.053 %, ff−40 −0.013/−0.842 %
  (negative step, output descending from 1.65 V). Sum +280 mV worst-case
  (vx1 +680, vdac −400; step 17.5 mV): err ≤0.22 % all corners.
  Decision-time residual ≤0.001 mV. Zero-sum drift ss105 −0.034 mV/cyc
  (tg w2 switches −0.064), vs Cf2=1 pF −0.135 (tg −0.255).
- Cf2=1 pF comparison: sum−800 err −2.49 % tt / −0.76 % ss / −2.73 % ff;
  decision residual ≤0.021 mV. Larger Cf2 improves step linearity/drift
  at equal bias.
- Idd 151.6–160.3 µA over corners/Cf (bias-dominated; Cf scaling is
  power-free at this bias) → **≈0.50–0.53 mW/ch @3.3 V, ×3 ch
  ≈1.5–1.6 mW always-on [E on M]**; duty-cycling/scaling owed [U].
- Area [E]: caps Cs+Cd+Cf=4.5 pF ≈2.25k µm²/ch MIM @2 fF/µm²
  (6.75k ×3; Cf2=1 pF would be 0.75k/ch); OTA keepout ≥18.7k µm²/ch
  (prior approved) dominates → Int2 ≈21k µm²/ch, ≈63k ×3, excl.
  switches/routing/shared bias.

## 4. Comparator sequence at frozen swing [M] + supply condition
Single-ended Vid steps at fs, cmfb_half+b1p, clk2 resolve 250 ns,
decision sampled clk-end−10 ns. Sequences: realistic k1
[180,−120,60,−30,8,−3,1.5,−0.8] mV, k0.25 = same/4, large-alt ±250,
overdrive-recover [300,−300,2,−2,1,−1,0.5,−0.5], small ±5…±1.
- tt27@3.3 / ff−40@3.6: all sequences correct every cycle incl.
  ±300 mV overdrive → ±0.5 mV next cycles; delay k0.25 ≤33 ns tt
  (first-cycle startup 41), ≤11 ns ff. Preamp CM at clk, k0.25 steady
  cycles: ≥1.585 V tt, ≥1.532 V ff (first cycle 1.506/1.365 startup
  transient); k1 steady CM 1.538–1.611 tt / 1.437–1.662 ff — k0.25
  keeps CM closer to 1.65 except startup.
- **ss105@3.3 V: all correct, k0.25 delay ≤55 ns steady (73 first).**
- **ss105@3.0 V: FAIL retained** — latch resolves to only
  0.08–1.6 V diff in 250 ns, first cycles wrong-sign, at k1 and k0.25
  alike (fixed ideal pb_t1/pb_t2 bias fixture [U]). No Int2 swing
  fixes this. Freeze is conditional on regulated ~3.3 V analog supply
  (LDO) **or** latch-bias/clock redesign + re-qual; supply-corner
  definition is an owner/upstream decision. Resolve window ≥150 ns
  gives ≥2.7× margin over ss105@3.3 steady delay.
- Kick into the real Int2 node NOT measured here (ideal Vid source;
  kick_peak≡0 by construction) — 093 floating-2 pF kick (CM 0.176 mV)
  + §1 state-perturbation injection are the evidence [U chain deck owed].

## Retained / next
Retained: ss105@3.0 V latch resolve FAIL; no full chain deck
(PGA→Int1→Int2→preamp+latch) at frozen k; Int2 OTA is ota_fc_v3 not
FC-mid; 0.25 pF cap matching/parasitics, Int2 kT/C and OTA offset MC,
comparator+Int2 joint MC, PEX/layout all [U]; 086-vs-physical loop
coefficient discrepancy upstream. Failures retired fully qualified: 0.
Next single experiments: (1) supply-corner decision + latch bias at
ss105 worst supply; (2) full chain deck at a2=b2=0.0625/Cf2=4 pF with
real kick loading and decision timing; (3) FC-mid OTA as Int2 core
re-qual (step/drift/Idd) before layout. Production HOLD, nothing pushed.
