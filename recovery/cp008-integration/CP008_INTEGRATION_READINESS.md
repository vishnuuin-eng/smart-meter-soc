# AEIC–SMART-METER-INTEGRATION-001 — CP008 Research Pilot Preparation

**Decision: CONDITIONAL_PASS preparation; BLOCKED execution; OWNER_APPROVAL_REQUIRED.**
No successful integration is claimed. AEIC code has not generated a smart-meter
sizing in this preparation, and no AEIC output has been independently verified
against the GF180 OTA. CP007 files were not modified; all CP008 writing is in
`recovery/cp008-integration/` only. No GF180 G0 live execution, no production
AEIC modification, repositories remain isolated.

Baselines: AEIC research `b59eb63` (registry 19 equations, RD-011B closeout,
qualification BLOCKED on Python 3.13, RD-012 HOLD); smart meter CP006
`d2ecd97` (CP007 running in parallel, not touched).

## 1. Equation registry audit (19 equations)

Registry: `prototypes/rd010/equations.py` `build_registry() -> Registry`,
frozen `REGISTRY`; evaluator `Equation.evaluate(**Quantity) -> Quantity`,
`derivative()`, `fd_derivative()`, `Registry.get/names/manifest()`
(`prototypes/rd010/registry.py`). Verified in preparation: 19 equations,
families adc/amplifier/clock/power/reference/sram; registry test 11/11 pass
(Python 3.12.3 supplementary, not prescribed 3.13 qualification).

| Applicability to single-stage folded-cascode OTA | Equations |
|---|---|
| Direct | `ota_gbw` gm/(2πCL); `intrinsic_gain` gm·ro (component, not cascode gain); `pelgrom_sigma_vth` A_VT/√WL (one pair) |
| Indirect (system/subsystem) | `thermal_voltage`, `bandgap_vref`, `quantization_snr_db`, `ktc_noise_v_rms`, `jitter_snr_db`, `sigma_delta_sqnr_db`, `walden_fom` |
| None | `two_stage_gbw` (Miller only), `ldo_efficiency`, `boost_duty`, `charge_pump_output`, `leeson_phase_noise`, 4× SRAM |

**Critical missing (absent from registry):** flicker-noise PSD/corner/integrated
noise (the CP005/CP006 blocker — no folded-cascode contributor terms, no GF180
K_F), thermal-noise density, settling, slew, cascode Rout/gain, poles/PM/zero,
mismatch-current/total offset, CMRR/PSRR, ICMR/headroom/swing/power/area,
device capacitances/fT, gm/ID sizing relations. Some exist as unregistered
RD-009 screening functions (`prototypes/rd009/eq_amp.py`: cascode_rout,
folded_cascode_gain, ota_slew, settling_time, input_noise_density,
mirror/diffpair mismatch) — screening only, no units/fences/derivatives,
not qualified substitutes. RD-011 adapter/MNA is two-stage Miller only;
`closed_loop.py` explicitly lists `folded_cascode_single_stage` unsupported.

**Pilot implication:** first execution step must register folded-cascode
equations (gain/Rout, poles/PM, slew, settling, thermal+flicker noise,
mismatch/offset, headroom) with units, validity fences, derivatives,
abstention — in research repo only, failing-first tests.

## 2. Solver-router and gm/ID LUT interfaces (exact)

Solver router `prototypes/rd005_solver_router.py`:
`route(problem: Problem, x0, budget: int) -> RouteResult`,
`Problem(name, evaluate: Callable[[ndarray],EvalResult], bounds (n,2),
eq_tol, margin_tol, n_corners, corrected_eq, homotopy_eq, ...)`,
`EvalResult(eq, margins, ppa)`, `verify_candidate()` fresh-check acceptance
(solver flags never trusted), hard budget, plateau stop, typed failures,
log-ratio residuals. Policy conflict to reconcile: RD-005 equality plan is
LM-first; RD-007/RD-008 policy is log-TRF default, RSASS gated escalation
only (`prototypes/rd007/ws4_solver.py`, `rd008/foundations.py`). CP008 must
pin log-TRF-default explicitly.

Sensitivity: registry analytic/FD derivatives; `fd_jacobian` +
`propagate_covariance` (`rd002_methods.py`); implicit-function
`sensitivity_matrix` (`rd003_ws2.py`); no adjoint for folded cascode.

gm/ID LUT `prototypes/rd005_lut_v2.py`: **synthetic only**
(`synthetic_only_unqualified`, devices nmos_synth/pmos_synth, invented
corners, EKV-flavoured truth, no PDK/BSIM/GF180 data).
`LutV2.predict_or_refuse(device, corner, *, w_um, l_um, temperature_k,
vgs_oriented_v, vds_oriented_v, vsb_oriented_v, method="pchip", quantities,
tol)` and `inverse_gm_id(device, corner, *, gm_id_target_per_v, w_um, l_um,
temperature_k, vds_oriented_v, vsb_oriented_v, id_target_a, method)` return
value-or-abstain dicts; no extrapolation; OP-47 derived requests always
abstain `op47_unresolved`. Axes W/L/T/Vgs/Vds/Vsb; quantities ID/gm/gds/gmb/
gm-ID/ID-per-W; **no capacitances, noise, mismatch, Vth, Vdsat**.
Evaluator identity is load-bearing: LutV2 default SciPy PCHIP ≠ separable
PCHIP (`rd006_lut_a1.py`) that boundary-passed qualification — pin and
requalify exact evaluator.

CPA: `aeic.cpa/1.0` (`prototypes/rd007/cpa_contract.py`) vs RD-011 ledger
`aeic.cpa.ledger/1.0` — not interchangeable; choose/map explicitly.
Headline CPA unknown without complete cost categories/telemetry.

## 3. GF180 device models and G0 gaps

Smart-meter side (already in use, separate project): gf180mcuD open_pdks rev
`354ca965`, ngspice-42, `design.ngspice` + `sm141064.ngspice`
(typical/ss/ff used; fs/sf never run), devices `nfet_03v3`/`pfet_03v3`
(BSIM4 level 54 v4.5, fnoimod=1, ef=0.95), Pelgrom mismatch in `fets_mm`
(par_vth pfet 6.66 / nfet 7.148 mV·µm, `par=m` correction mandatory,
`sw_stat_mismatch` default off), flicker NOIA/NOIB/NOIC in `noise_corner`,
`fnoicor=0` as-extracted vs `fnoicor=1` worst-case (×10.9/×12.5 NOIA).
No cap mismatch model, resistor MC zero placeholders, no silicon correlation.

AEIC G0 gaps (all BLOCKED, none executed here): G0/O0 pinning + licence
verification from pinned tree, quantity-registry mapping for ngspice OP
outputs (OP-47 explicitly unmapped, never substituted), known-answer
fixtures, device/corner/geometry legal ranges, noise/mismatch coverage
verdicts, LUT characterization on GF180 (synthetic LUT cannot size GF180),
evaluator requalification, Python 3.13 prescribed-environment rerun.
Smart-meter GF180 use does **not** satisfy AEIC G0 (RD-007 readiness §10,
RD-008 adapters). Pilot execution therefore needs either (a) owner G0
approval exactly as worded, or (b) explicitly scoped smart-meter-side
execution using AEIC methods with evidence labelled smart-meter/open-PDK,
not AEIC qualification. Recommendation: (b) for pilot speed, (a) remains
the AEIC gate — owner decides, do not conflate.

## 4. Three comparable candidates (defined, not executed)

OTA: single-ended folded cascode, PMOS input, NMOS fold+cascode, PMOS
cascode mirror load, VDD 3.3 V, Ibias 12 µA, CL 1 pF follower / SC Int1
2/2/4 pF, fs 819.2 kHz (`adc/ota_fc_v3.spice`, `adc/bias_gen.spice`).

| | A: CP006 baseline | B: manual fold W&L×4 | C: AEIC-generated |
|---|---|---|---|
| Fold devices | nfet 50/2 ea, 60 µA/side | nfet 200/8 ea (generated deck, not in adc/) | TBD by pilot execution — not yet generated |
| Flicker ND tt | 13.09 µVrms | 4.98 µVrms | measure identically |
| Pred. SNDR 201 mV | 80.5 dB, 0/32 FAIL | 87.4 dB 32/32 tt, 87.1 29/32 ss; fnoicor=1: 78.5 FAIL | same estimator/seeds |
| Power/OTA | 0.515 mW | 0.539 mW (+0.024) | measure |
| Gate area/OTA | 2240 µm² | 5240 µm² | measure |
| Gain/GBW | 69.2 dB / 23.9 MHz tt, PM 33–35° β=1 | BW 28 MHz follower, settling unchanged | measure |
| Offset σ | 1.23 mV tt | not re-measured (bias-ref unscaled — must fix) | MC required |
| Iterations/CPA | manual history, uncounted | 1 manual step + variants | counted evals, CPA ledger |

Candidate C definition: sizing produced by registered folded-cascode
equations + GF180-characterized gm/ID LUT + log-TRF router, starting from
same spec/bounds as B, budget predeclared, abstention allowed and reported.
No C numbers exist yet; any table entry before execution is BLOCKED.

## 5. Identical conditions, acceptance, evidence

Freeze for all three: ngspice-42, PDK rev 354ca965, design+sm141064
typical/ss/ff, VDD 3.3 V, Ibias ideal 12 µA, follower CL 1 pF, CM 1.65 V,
27 °C baseline (+ −40/85/125 variants), switches default, both
fnoicor=0 and =1 reported, mismatch on for MC (par=m), SC Int1/Int2 decks
fs 819.2 kHz φ 534 ns, SNDR estimator CP004 behavioural M=32 paired seed
20261224 at 201/20 mVpk 500 Hz post CIC+droop (labelled estimate, no
transistor SNDR FFT), 20 mV failure retained.
Acceptance (provisional internal, not regulatory): SNDR ≥85 dB median +
pass-rate at 201 mV both flicker corners reported separately; gain/GBW/PM,
slew, settling @490 ns, offset σ, power, gate+layout area, PVT tt/ss/ff,
iterations, wall time, CPA. Evidence: decks, logs, seeds, hashes,
measured-vs-estimated classification, failing-first tests for new equations,
independent verification (verifier ≠ solver) before any valid-design count.

## 6. Metrics and CPA plan

Correctness (OP/headroom/no systematic offset), noise (white+flicker ND,
corner), SNDR (201/20 mV, both fnoicor), PVT robustness, power, area
(gate + layout estimate), iteration/eval count, wall time, human time,
characterization cost amortized, verification cost, false-accept risk.
CPA denominator verified-valid only; unknown costs stay unknown (null),
headline CPA unknown until categories complete. Compare A/B/C on same
ledger; manual baseline human/iteration cost reconstructed honestly or
marked unknown, never zero.

## 7. Physical-design implications

Available today: Magic 8.3.715 (workspace) DRC/extract/PEX, netgen LVS,
cap-array CC v3 + resistor primitives qualified nominal. Not available:
OTA layout (none exists), KLayout foundry DRC (0.28.16 crashes, 0.30.9
install approval-gated), xschem, gLayout/ALIGN (not installed, licence
unresolved, post-MVP pilot only). Pilot layout scope: scripted Magic PCell
OTA layout candidate + DRC/LVS/PEX nominal only; mismatch/layout-parasitic
qualification BLOCKED; fold×4 junction/overlap cap + cascode-node pole
unevaluated. No layout automation claim.

## 8. Isolation, gates, approvals requested

Repository isolation preserved; production AEIC untouched; RD-012 HOLD;
OP-47 unresolved; Python 3.13 blocked; smart-meter CP007 stop gate intact.
Explicit owner approvals requested:
1. Pilot execution scope: (a) AEIC G0 as worded, or (b) smart-meter-side
   methods pilot with non-AEIC-qualification labelling (recommended first).
2. Register folded-cascode equations in research repo (failing-first).
3. GF180 gm/ID characterization campaign budget (devices/corners/grid,
   evaluator pin) — or defer LUT and pilot equations+router only.
4. Candidate C budget caps (evals, wall time, MC N) and acceptance freeze.
5. KLayout install remains separate approval; layout scope as §7.

**PASS:** registry/router/LUT/CPA interfaces audited exact; candidates and
identical conditions defined. **FAIL:** flicker equation + GF180 LUT absent;
baseline SNDR fail retained. **BLOCKED:** execution, G0, Python 3.13,
KLayout DRC, mismatch-qualified layout, headline CPA.
