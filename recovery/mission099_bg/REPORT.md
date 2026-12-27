# Mission099 — BG only: full trim MC, hysteresis, flicker keep/drop

2026-12-27, GF180MCU 3.3 V smart-meter AFE, **schematic only, layout
gated, NO push, production HOLD, temp gates ≤105 °C (125 °C margin
only, not run), POR42 NOT executed**. Owner sequence one-by-one: BG
after Mission098 LDO. Labels: [M] measured ngspice-42 deck here,
[E] arithmetic/model on [M], [B] behavioral element, [U] unqualified.

Candidate stack: `bg092_cand` verbatim (md5
1805120bcc52c6aff24a9054a9d6194e, verified) + `bg094_dac_wide`
standw=10.5u outw=6u rzlen=33u cgplen=160u (×2 trim + lead comp) +
`bg090_ptat` **standk=3.7** (094 recentre recommendation, first full
MC here) + Bcurv [B]. Deck loads 47 pF/100 MΩ as 090–094.

**Verdict: BG NOT closed / NOT_QUALIFIED. Failures retired:
1 schematic-level (trim-range saturation after widening — full MC
below) + trim-target candidate for cold-curvature gate fail.
0 fully qualified (layout gated).** Retained: flicker FAIL at
fnoicor=1 with chopping decided DROP (insufficient), detector
hysteresis small with both fix attempts rejected integrated,
ss PTAT raw-code tail, OP solver alternate states (repair proven).

## 0. Anchor reproduction [M, scripts/run099_anchor.py]

094 anchor exact: standk4.8 tt27 centre off −3.36 mV, Idd 121.0 µA,
range +81.0/−71.0 mV. standk3.7 nominal centre offsets
tt −10.51/−8.55/−7.53/−7.20 mV at −40/27/85/105 °C (Idd 99/121/141/
147 µA), ss105 +0.64 mV/123 µA, ff105 −11.35 mV/184 µA. Gains
gc −0.585/−0.586 mV/code, gp85 −0.692/−0.690 mV/code (tt/ff).
Tran anchor ff−40 r50: nb+ 30.1 mV, settle 70 µs, release vref
0.658 V; ss−40 r50 nb+ 0.0, settle 117 µs.
OP alternate states reproduced (ss−40 centre OP 0.945 V vs tran
1.2100 V; ss27 cc144 0.549 V; ss105 cc255 0.410 V). Repair proven
[M, run099_op_repair.py]: DC vdd-sweep continuation reaches the
tran-operational state in all 3 cases (1.210/1.204/1.148 V);
gminsteps/strong-nodeset do not. MC below auto-repairs and counts
collapsed rows, never drops them.

ff−40 collapse margin [M]: spc2 saturation margin 48 mV at
VDD 3.0/3.3/3.6 (VDD-independent), next-worst device ≥555 mV;
ss−40 spc2 44 mV (3.0/3.6 V decks; 3.3 V OP collapsed, repaired
state is the operational one). No ff−40 core collapse; tight device
remains spc2 as 092/093. sdet margin negative = detector device in
triode by design (standing current), not a collapse.

## 1. Full trim MC after widening [M, scripts/run099_trim_mc.py]

Fresh seeds, two-temp (27+85 °C) closed-loop const+PTAT solve,
one Newton iteration if |e|>0.35 mV, sign-directed const-code search
(cc±1..3 at 27/85) if max|err|>1.0 mV, verify −40/27/85/105 °C.
**Gates (091–094 provisional internal, not regulatory, not relaxed):
max|err| ≤1.824 mV vs 1.216 V, box ≤25 ppm/K over −40..105 °C.**

| set | n | untrim27 mean/σ mV [σ CI95] | cc_raw mean/σ | pc_raw mean/σ | sat | gate | maxerr max/mean mV | box max/mean ppm/K | repairs |
|---|---|---|---|---|---|---|---|---|---|
| glob_tt (501–564, global+mismatch) | 64 | −8.04/10.42 [8.88,12.63] | 105.3/20.4 | 41.0/4.1 | 0 | **64/64** | 1.453/0.790 | 9.47/4.93 | 11 |
| mis_ss (601–632) | 32 | −2.87/11.24 [9.01,14.94] | 102.5/22.3 | 52.9/4.9 | 0 | **32/32** | 1.815/0.800 | 11.37/5.01 | 24 |
| mis_ff (701–732) | 32 | −14.23/11.90 [9.54,15.81] | 100.3/24.1 | 35.5/5.0 | 0 | **31/32** | 1.877/0.941 | 10.22/6.31 | 1 |

- **Trim-range saturation retired at schematic level**: 0/128
  saturated, const codes 70–157, Gaussian const tail [E]
  1.3e-7 (glob) / 2.2e-6 (ss) / 1.6e-5 (ff) vs 0.94 % pre-widening
  (093/094). Mean±3σ cc_raw glob [44,167] inside [0,255] with
  margin. σ_glob 10.4 mV at n=64 (CI excludes neither 12.2 nor
  12.9 prior n=16 estimates; range headroom covers CI-high σ).
  Resistor mismatch/package shift still unmodelled [U] — σ is a
  lower bound, headroom is the mitigation.
- **Cold curvature is now the limiter**: err−40 mean −0.77/−0.76/
  −0.93 mV, σ 0.39/0.41/0.48 mV (glob/ss/ff); err27/85/105 means
  ≈0/+0.02..0.13 mV, σ≈0.21–0.25 mV. ff seed721 fails gate at
  −40 °C only (−1.877 mV, box 10.2 passes). Bcurv is [B] — real
  curvature may differ [U].
- **Trim-target candidate [M subset]**: target 1.2164 V (+0.4 mV
  curvature centring, gate unchanged) re-trimmed worst-8 rows/set
  with full flow incl. search (run099_trim_target.py): **24/24
  pass**, worst maxerr 1.81 mV (ss602, codes unchanged), ff721
  1.877→1.23 mV. Shift analysis on all 128 rows [E] predicts
  128/128, worst 1.48 mV. Full MC at new target owed before freeze;
  do not claim 128/128 measured.
- **ss PTAT tail retained**: pc_raw ss mean 52.9 σ4.9, max 62.2,
  Gaussian tail pc>63 ≈1.9 % [E]; final codes after Newton/search
  max 52/63, 0 saturated observed. One-shot solve would clamp
  ~2 % of ss dies; iterative trim flow (as simulated) absorbs it.
  standk trade (2.74 lowers pc, worsened −40 curvature in 094)
  remains an owner-level recentre choice, not taken here.
- Trim flow cost: ≤16 measurements/die worst row (search rows),
  typical 6–8. Idd at trim27: glob 121.3±2.0 µA, ss 100.5, ff 151.0.

## 2. Hysteresis [M, scripts/run099_hyst.py]

Detector standalone (vref PWL 0→1.3→0, st crossing 1.0 V):
base trip_up 0.708/0.928/0.703/0.699/0.486 V and hysteresis only
**5/7/4/7/4 mV** (tt27/ss−40/ff−40/ss105/ff105). Release vref in
integrated tran 0.66–0.95 V corner-dependent (ss−40 late release
0.947 V r50 — seed stays on longer at cold ss, nb+ still 0).
**POR091 comparator hysteresis 23–30 mV** (delta_up 0.297–0.459 V
vs nt1, corners tt27/ff−40/ss105/ff105) — Pandey-class, as designed.

Two detector fix attempts, both rejected by integrated measurement:
1. XRfb st→ddet resistor: loads st, trip_up falls, hysteresis
   31→2 mV (tt27, vs its own open control), 250u prevents arming.
2. Xhys stb-gated NMOS pulldown (w0.5/L40 + ppoly degeneration):
   standalone Schmitt works (hysrlen1000u: hysteresis 17–24 mV,
   trip_up unchanged; 3000u: 7–11 mV) **but integrated slow-ramp
   chatter**: rfb1000 st episodes up to 22 (ff−40 r5000), 7/32
   decks chatter; rfb3000 up to 13 (ss−40 r5000), 6/32 chatter.
   Mechanism: stb intermediate during slow ramp → premature
   seed-off cycling. nb+ improves (33.1→6.8/24.0 mV max) but
   chatter is disqualifying.

Base integrated (32 decks: corners×ramps 1/50/1000/5000 µs +
ss/ff−40 mismatch seeds801–808 r50): **32/32 started, nb+ max
33.1 mV ≤50 gate, 0 over, vref pp 0.000 mV late, chatter 1/32**
(ss−40 r1000 stEp3, self-retrying, vref/nb unaffected in-deck).
Dip 3.3→1.0 V/200 µs tt27/ss−40: vref dip min 0.805/0.919 V,
seed does not re-arm (st max 0.00), recovery clean — brownout
containment remains bias_valid/POR/brownout-comparator job
(093/094), not detector re-trigger. **Decision: do not adopt Xhys;
detector hysteresis 4–7 mV retained limit, contained by
bias_valid dwell (094 FSM) + POR hysteresis.** A dwell-gated
(digital) hysteresis enable is the owed system-level option [U].

## 3. Flicker keep/drop chopping [M+E]

Noise at vref, 47 pF load, tt27 (run099_noise.py):
fnoicor=0 (as-extracted) PSD 25.8 µV/√Hz @1 Hz, integrated
0.1–500 Hz **72.1 µVrms** (0.1–10 Hz 55.8); fnoicor=1 (PDK
worst-case, ~11–12.5× PSD coeff) 88.9 µV/√Hz @1 Hz,
**245.1 µVrms** (0.1–10 Hz 192.0, 10–500 Hz ~154 [E RSS]);
ss105 f1 278.1 µVrms. 220 pF load: low-f unchanged, 100 kHz PSD
135→34 nV/√Hz. Provisional budget [E]: multiplicative ref error
for 85 dB SNDR ⇒ ≤68 µVrms in band — **f1 fails by 3.6×, f0
marginal**. Budget is provisional (0.1–10 Hz wander is gain drift,
partially averaged in energy metering; system derivation owed [U]).
fnoicor=0 is not a fix; model uncertainty is a foundry question.

Decomposition [M, run099_noise_decomp.py + run099_idealamp_noise.py]:
PFET flicker 71 % / NFET 29 % of 0.1–500 Hz variance (noia-off
diagnostics); DAC+PTAT 5 %. Ideal-amp [B] core (servo replaced by
tanh-limited VCVS, OP exact): outside-amp noise f1 184.7 µVrms,
f0 53.6 µVrms ⇒ **servo-amp share only 43–45 % of variance;
outside-amp (mirrors/PNP/R) flicker dominates** — opposite of the
offset decomposition's amp share, same conclusion as 092-C for
offset (outside dominates). Area-scaling variants (m×4, sin L×4)
*increased* modelled noise — PDK flicker scaling is suspect and
area upsizing cannot be claimed as a lever in-model [U, foundry
query material]. Standalone amp inoise f1 11.0 µV/√Hz @1 Hz
cross-checks amp share order.

Chopped estimate [E folding, ngspice has no pnoise/tran device
noise — 093 proof]: chopping removes amp flicker, adds folded amp
PSD near 100 kHz (small, ~13 µVrms class) + ripple. Chopped total
≈185–190 µVrms f1 (−24 % rms), ≈54 µVrms f0. **Still fails f1
budget by ~2.7×.** Port verified [M]: bg099_chop chopw1u+220 pF
paired tran seeds901–904 ripple 0.30–0.52 mVpp (092 recipe holds),
on−off avg −0.95..+2.14 mV (amp offset removal, trim-absorbed),
nb+ ≤1.5 mV tt27.

**Decision: DROP chopping** — for offset (092) and now for flicker:
it buys only −24 % rms against a 3.6× f1 deficit, at ripple +
220 pF (~0.11 mm² drawn) + clock cost. **Flicker FAIL retained,
NOT_QUALIFIED.** Binding constraints: outside-amp flicker +
fnoicor model uncertainty + provisional budget. Owed levers, in
order: (a) system budget derivation (how much 0.1–10 Hz ref wander
energy accuracy actually tolerates, calibration interval);
(b) foundry fnoicor validation (existing query pack, unsent,
owner-gated); (c) mirror DEM/dynamic matching study (outside-amp
term — the only circuit lever that addresses the dominant share);
(d) reference filtering/calibration architecture. Do not re-litigate
chopping without (a)/(b) changing the numbers.

## 4. PPA

Idd [M]: 121 µA tt27 centre (glob trim mean 121.3), 82 µA ss−40,
123 µA ff−40/ss105, 147 µA tt105, 184 µA ff105. Area [E,
scripts/area099.py]: drawn gate+cap+resistor total 28.3k µm²
(core 13.5k + const DAC 11.7k + PTAT 3.1k); layout estimate
57–113k µm² (×2–4 drawn, fingers/dummies/guards/routing) =
0.06–0.11 mm², ~0.5–1 % of 3.3×3.3 mm die. No fit claim (layout
gated). Chopping dropped saves 220 pF (~110k µm² drawn) + clock.

## 5. Limits / owed [U]

No layout/PEX/DRC/LVS; Rz ideal-R in DAC comp (ppoly realization
owed, 094); Bcurv [B] curvature; resistor mismatch/package shift
unmodelled; full trim MC at target 1.2164 V owed; ss PTAT tail
trim-flow dependence; detector hysteresis 4–7 mV (dwell-gated
option owed); flicker FAIL f1 + budget/model uncertainty; OP
alternate states at ss corners (repair proven, solver fragility
retained); real vref load vs 47 pF/100 MΩ deck; bias_valid/POR42
owner-reserved; production HOLD. Nothing pushed.

Files: REPORT.md, README_RERUN.md, MANIFEST.sha256, src/ (bg092_cand,
bg094_dac_wide, bg090_ptat_dac, por091 verbatim copies; bg099_hys,
bg099_chop, bg099_noisevar, bg099_idealamp generated),
scripts/ (common099, make099_variants, run099_anchor,
run099_op_repair, run099_trim_mc, run099_trim_target, run099_hyst,
run099_noise, run099_noise_decomp, run099_amp_noise,
run099_idealamp_noise, area099, probe_rerun), decks/ logs/ results/.
raw/ CSVs excluded from ZIP (52 MB, regenerable by rerun; listed in
README_RERUN). Rerun: see README_RERUN.md.
