# Mission129 — Mosplot optimizer vs our solver, one-OTA A/B (no push)

## Verdict
**Tie on design outcome; Mosplot optimizer qualified as working, no advantage
shown on this problem. Analytic-model error >> optimizer difference.**
Production HOLD, AFE not closed, 0 fully qualified. No push.

## Protocol (predeclared in `src/run_ab.py` docstring)
ota_fc_v3 folded-cascode OTA, CL=1pF. Ngspice gate ss/105C: gain>=60dB,
UGB>=10MHz, PM>=45deg (frozen EVO-001 specs). Knobs identical bounds:
input gm/ID [2.5,10], Ibias ref [5,20]uA, Ccomp [0,3]pF; minimise Ibias
subject to analytic margins gain>=63dB, UGB>=11MHz, PM>=48deg.
Identical analytic equations both arms; arms differ in evaluator+optimizer:
- Arm M: Mosplot Optimizer (CMA-ES+SLSQP, pinned 0.7.0) + Mosplot
  DeviceTable on ss LUT.
- Arm O: our sensitivity-guided trust-region solver (FD Jacobian, counted)
  + CP008 PCHIP-log LUT evaluator (ss).
LUT T27/Vsb=0 both arms. Model-eval cap 600/arm. Quantise W_in to input
multiplier, identical ngspice deck + identical repair rule, 8 sims/arm,
stop at first PASS. Baseline anchor shared. Winner tt27/ff105 spot-check
separate from repair budget.

## Model-calibration iteration (disclosed, v1 retained)
v1 (`results/ab_results_v1_modelcal.json`) exposed two real defects:
1. Mosplot optimizer could not load Mission127 table (no `w` in
   device_parameters, no cgs/cgd/cdd) — SI table rebuilt here
   (w=10um, cgs/cgd/cdd = 0.67/0.33/0.33 of cgg approx).
2. PFET axis sign: Mission127 export stored positive magnitudes;
   Mosplot DeviceTable looks up PFET at negative vds, silently clamping
   to the vds=0.2 edge (pfet gds_id 215x off, gain analytic 39dB).
   Fix: PFET vds axis negative, vgs swept 0->-VDD descending (per
   GmIdTable docstring). After fix evaluators agree (below).
Cascode analytic Vds set 0.35V (near-triode, measured headroom), input
0.55V. v2 is the counted run; protocol/specs/budgets unchanged.

## Results [M] (v2, `results/ab_results.json`)
Baseline anchor ss105: gain 68.31dB, UGB 20.61MHz, PM 33.29deg FAIL
(replicates EVO-001 pilot exactly).

| | Mosplot | Ours |
|---|---|---|
| knobs gmid/ib_uA/Ccomp_pF | 2.50 / 10.914 / 1.088 | 2.50 / 10.883 / 1.083 |
| model evals | 300 | 280 |
| optimizer wall | 0.41 s | 3.69 s |
| analytic gain/UGB/PM | 90.8dB / 8.32MHz / 37.9deg | 92.3dB / 8.31MHz / 37.8deg |
| quantised m / W_in | 3 / 13.8um | 3 / 13.8um |
| ngspice sims to first PASS | 4 | 4 |
| final ss105 gain/UGB/PM/Idd | 65.59dB / 10.04MHz / 50.53deg / 57.2uA | 65.58dB / 10.03MHz / 50.50deg / 57.2uA |
| tt27 spot | 66.82dB / 11.74MHz / 49.65deg PASS | 66.81dB / 11.73MHz / 49.66deg PASS |
| ff105 spot | 67.68dB / 10.50MHz / 47.17deg PASS | 67.45dB / 10.47MHz / 47.23deg PASS |

Both optimizers hit the gm/ID lower bound (strong inversion, as baseline
gm/ID~2.7) and converged to within 0.3% Ibias of each other. Mosplot
wall-time advantage is evaluator speed (fast table vs CP008 inverse
root-find), not search quality. Final UGB margin thin (+0.3-0.4%) —
repair rule stopped at first pass by protocol, not a recommended design
point; EVO grid winner (m12/Ib12/C1.25, UGB 12.04MHz, Idd 60.9uA) has
more margin at +6% current.

## Honest limits
- Analytic model error dominates: gain +20dB optimistic, PM -18deg
  pessimistic, UGB +10% at quantised point. Neither optimizer can beat
  its model; identical repair rule (Ccomp x0.7 steps, 4 sims) rescued
  both. This A/B qualifies optimizer plumbing, not sizing signoff.
- Single corner analytic (ss T27 LUT), no noise/mismatch/flicker/area,
  other devices fixed, Ccomp is load cap not Miller comp.
- CPA unknown (human/licence unpriced); sim/eval counts measured only.
- Mosplot table needs SI units + signed PFET axes + cap split before its
  optimizer is usable on GF180 — now documented/fixed in this mission.

## Adopt / reject
- ADOPT: Mosplot Optimizer as alternate search engine behind our
  verifier (fast, converged, identical outcome).
- REJECT: replacing our solver/evaluator — no measured advantage;
  CP008 evaluator remains signoff, ngspice decides.
Next: analytic-model calibration (gain/PM) or multicorner Mosplot
recorner test; then back to layout bottom-up (Int1/Int2/COMP).
