# OTA v3 — systematic offset fix (2026-12-18, scheduled step 14)

Milestone 5m: ota_fc_v3.spice — folded-cascode OTA with a true
diode-connected cascode current-mirror load, fixing the v2
systematic follower offset (user directive 2026-12-17: fix OTA
offset, target <5 mV). Same interface convention as v2
(single-ended output, follower feedback to inn), minus the
pb_cascp/pb_out ports (mirror gates are now internal diode
nodes). Verification: `python3 run_ota_v3_sims.py` (follower DC
offset vs CM, op points, L-servo AC, follower settling, SC
integrator) + `python3 run_mod1_v3_sims.py` (closed-loop
modulator re-run with v3, step 13 harness). GF180MCU 3.3 V
devices, ngspice-42 sm141064 tt/ss/ff.

## Root cause (measured in v2 before changing anything)
v2's left cascode-drain node `na` sits between two independent
current sources (PMOS cascode from bias_gen pb_cascp, NMOS
cascode from nb_cascn) with nothing to define its voltage — a
continuum of DC solutions. Follower .op sims settle it in a
triode branch: na = 0.21 V, nd1 = 0.21 V vs nd2 = 1.21 V (tt,
CM = 1.65 V), i.e. the left NMOS cascode + fold device in
triode. Follower offset: −5.8 mV tt / −6.5 mV ss / −5.7 mV ff
at CM 1.65 V, collapsing to −33 mV tt and −93 mV ss at
CM 2.1 V. The v1 −62 mV follower offset (user directive) has
the same topology origin. Beyond offset, a floating bias node
is a startup-robustness flaw: which branch the real circuit
wakes up in is not controlled by design.

## Fix
True cascode current-mirror load: both PMOS mirror gates are
diode-connected on the left branch (mpref gate=drain=nb,
mpc1 gate=drain=na) and drive the right branch. na is then
defined by the diode stack at the left branch current
(12 µA at balance, set by fold-minus-input KCL), nd1 by the
NMOS cascode Vgs at that current — no floating node.
Mirror sources m3 (W30 µ) and cascodes m12 (W120 µ) size the
diode drops for cascode saturation headroom. Input pair,
fold sinks, NMOS cascodes and all currents unchanged from v2.

## Failed iterations (measured, superseded)
1. Diode-connect only the PMOS cascode (mirror sources still
   pb_out-biased): na still floats (mirror source compliance
   vs NMOS cascode) — .op again finds na = 0.28 V triode
   branch. Offset only −5.8 → −4.5 mV tt; GBW measured at the
   bad bias point collapses to 11.4 MHz; ff 100 ppm settle
   455 ns. Rejected.
2. True cascode mirror at m2/m8 sizing: offset fixed
   (−0.06/−0.49/0.00 mV tt/ss/ff @CM 1.65) but ss left-cascode
   margin na−nd1 was only 38 mV. Superseded by m3/m12 below.

## Measured results — OTA standalone (final m3/m12 sizing)
Follower DC offset (vout − Vin), all corners tt/ss/ff:
- CM 1.65 V: tt 0.00 mV, ss −0.18 mV, ff 0.00 mV
  (v2: −5.77 / −6.49 / −5.74 mV). Target <5 mV PASS, ~30× margin.
- CM sweep 1.2–2.0 V: worst case −0.53 mV (ss, CM 2.0);
  ff CM 1.2 +0.60 mV. (v2 ss CM 2.0 was −46.8 mV.)
Op points @CM 1.65: nd1 ≈ nd2 at all corners (tt 1.198/1.199 V,
ss 1.045/1.091, ff 1.306/1.306); na = 1.37/1.11/1.63 V;
nb = no (mirror symmetry by construction).
Known thin margin: ss na−nd1 = 63 mV (left NMOS cascode near
saturation edge) — gain/offset/integrator all still pass at ss
(measured below); flagged for layout/Monte-Carlo follow-up.
AC (L-servo diff drive, CL = 1 pF): gain 69.2/68.9/69.4 dB
(spec >60 PASS), GBW 23.9/23.8/24.8 MHz (spec >10 PASS),
PM 33–35° at beta = 1 (known item, as v2's ~38°; integrator
beta ≈ 0.4 verified below).
Follower settling (100 mV step, CL = 1 pF): 100 ppm in
96/95/93 ns tt/ss/ff (budget 610 ns PASS); 0.1% in ≤70 ns;
final value 1.7500/1.7498/1.7500 V (offset ≈ 0 at 1.75 V too).
SC integrator (step-10 TB, v3 OTA): per-cycle step
+100.2 mV tt / +99.9 mV ss / +100.2 mV ff vs 100 mV ideal —
coefficient error ≤0.25% (v2 was −2.9%). Phi2-end settling
residual ≤0.009% of step (v2 ≤0.06%).

## Closed-loop modulator re-run (v3 integrator OTA)
sd_mod1 with ota_fc_v3 (bandgap + servo v2 unchanged);
`python3 run_mod1_v3_sims.py` (step-13 harness, v3-suffixed
decks/raws). Tests run this step: DC density tt 0 mV and
+200 mV, ss +200 mV, 2 kHz sine tt. (Step-13 points +100/
−200/+320 mV and ff +200 mV were not re-run: the loop
coefficients are unchanged and verified at all corners in
the SC integrator TB above; tt/ss lock + sine are the
offset-sensitive checks.)
- DC density (n = 131): tt 0 mV → 0.496 (expect 0.500;
  v2 also 0.496 — density at n = 131 is noise-dominated,
  sigma ~0.04); tt +200 mV → 0.244 (expect 0.250; v2 tt
  smoke 0.229); ss +200 mV → 0.252 (expect 0.250; v2 0.244).
  Loop locks at tt and ss with v3.
- Sine (tt, 2 kHz, 200 mV amp, 128-sample moving average):
  fitted offset −0.2 mV (v2: −9.1 mV) — the in-loop OTA
  offset is eliminated, matching the standalone ~0 mV
  follower offset. Droop-corrected amplitude 197.0 mV
  (−1.5%; v2 197.5 mV, −1.2% — same loop gain, sinc1 droop
  x0.846 accounted). Residual 3.0 mV rms (v2 4.0 mV).
  Integrator excursions 0.70–2.42 V in the sine test.
- Supply: tt DC tests 599–622 µA / 1.98–2.05 mW, sine
  630 µA / 2.08 mW, ss 466 µA / 1.54 mW — unchanged from v2
  (590–633 µA tt, ss 459 µA). Bias points in-circuit
  unchanged (pb_tail 2.12 V tt).

## PPA (this step)
- OTA + bias_gen supply: 155–157 µA @3.3 V = 0.51–0.52 mW
  (v2: 154 µA / 0.51 mW — unchanged; the fix is topology, not
  bias current).
- Area: mirror devices larger (sources W30 µ vs W10 µ,
  cascodes W120 µ vs W40 µ) but OTA active area stays
  ~0.003 mm² est. bias_gen's pb_cascp replica branch is now
  unloaded for this OTA (still instantiated in sd_mod1; the
  bandgap's internal bias_gen still needs it for its v2
  servo) — removing it from the modulator bias_gen instance
  is a later ~12 µA saving.
- Accuracy PPA: integrator coefficient error −2.9% → ≤0.25%
  and modulator input offset (below) removed at zero power
  cost — this was previously a calibration burden on every
  meter.

## Known items / next
- Random mismatch: nominal sims have no device mismatch, so
  the ~0 mV offsets above are the systematic component
  (eliminated by symmetry + defined bias). Random offset
  needs Monte Carlo / matched layout (common-centroid input
  pair + mirror) — layout step.
- ss left-cascode saturation margin (63 mV): re-check after
  any bias change; candidate fix is a small nb_cascn trim.
- bandgap.spice servo still uses ota_fc_v2 (its +9.5 mV
  offset is R1/R2-trimmed, step 12). Adopting v3 there needs
  an R1/R2 re-trim — later step, with the servo bias
  scale-down (~0.4 mW) already queued.
- PM ~33° at beta = 1 unchanged (cascode-pole item from
  step 10); integrator operation at beta ≈ 0.4 is verified.
- Next per plan: 2nd-order modulator on these blocks,
  decimator integration, peripherals, PnR.

## Files
ota_fc_v3.spice, run_ota_v3_sims.py, OTA_V3_RESULTS.md (this
file); sd_mod1.spice updated to v3 (bandgap servo unchanged),
run_mod1_v3_sims.py; generated tb_v3_*/tb_*_off_*/tb_sc_int_v3_*
decks + tb_mod1v3_* decks beside the scripts (raws regenerable).
