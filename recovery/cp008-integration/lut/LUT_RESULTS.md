# CP008 part 2 — GF180 gm/ID LUT (bounded characterization)

**Verdict: PASS (bounded pilot scope).** Smart-meter-side open-PDK evidence
only — **not AEIC G0**, no AEIC qualification claim, research repo untouched.
Written only under `recovery/cp008-integration/lut/`.

## Setup (pinned)
- ngspice-42 (`~/workspace/tools/ngspice/bin/ngspice`), gf180mcuD open_pdks
  rev `354ca965b3ea7bc881dc849e27f00d1e1d7a2376`, `design.ngspice` +
  `sm141064.ngspice` typical/ss/ff (fs/sf not characterized).
- Devices `nfet_03v3`/`pfet_03v3`; oriented voltages (positive magnitudes).
- Grid: L = 0.5,0.7,1,1.4,2,2.8,4,5.6,8 µm × Vds_or = 0.2…3.3 V (11 pts)
  × Vgs_or = 0.30…2.00 V step 0.025 (69 pts); W=10 µm, Vsb=0, T=27 °C.
  **40,986 OP points, 95 s wall.** Quantities from BSIM OP: id, gm, gds,
  gmbs, vth, vdsat, cgg (cgs/cgd in raw CSV).
- Evaluator pinned (identity load-bearing):
  `separable-pchip-vgs>log10L>vds/scipy-1.11.4/log10[id_per_w,gm_id,gds_id,cgg_per_w]`
  — separable PCHIP, axis order Vgs→log10(L)→Vds, no extrapolation.
  Note: this SciPy (1.11.4, Python 3.12.3 supplementary) is **not** the AEIC
  prescribed environment; requalify exact evaluator before AEIC-side use.
- Coverage: gm/ID ≈ 0.5–27.6 /V; ID/W from sub-pA/µm to ~190 µA/µm (nfet ff).
  Derived: intrinsic gain gm/gds, fT = gm/(2π·cgg), ID/gm at given total W
  (fingered m/par=m, finger ≤10 µm — single-finger W≈225 µm has **no valid
  GF180 model bin**, measured ngspice error; total-W scaling is via fingers).

## Abstention contract (value-or-abstain, typed reasons, never extrapolated)
Unknown device/corner (incl. fs/sf), nonfinite input, Vsb≠0, T≠27 °C,
L/Vds/Vgs out of range, total W outside 2–1000 µm, unsupported quantity
(noise/flicker/mismatch/cap-mismatch — **not in this LUT**), gm/ID target
outside achievable range, nonmonotonic gm/ID. 10/10 probes abstained typed.

## Holdout validation vs direct ngspice (seed 20261220, 240 off-grid points)
Random device/corner, L log-uniform 0.5–8, Vds 0.2–3.3, Vgs 0.35–1.95,
W log-uniform 2–1000 µm (fingered). Predeclared p95 tolerances, all PASS
after one grid densification (v1 coarse grid: ID p95 3.8%, gds/ID p95 13.3%
— FAIL, retained here; same seed/tolerances rerun):

| quantity | median | p95 | max | tol (p95) |
|---|---|---|---|---|
| ID | 0.15% | 2.43% | 10.2% | 3% PASS |
| gm/ID | 0.022% | 0.40% | 1.42% | 2% PASS |
| gds/ID | 0.47% | 5.22% | 53% | 10% PASS |
| cgg/W | 0.026% | 0.54% | 2.47% | 5% PASS |
| Vdsat | 0.05 mV | 2.16 mV | 5.37 mV | 15 mV PASS |
| inverse Vgs (n=60) | 0.26 mV | 3.74 mV | 5.73 mV | 10 mV PASS |
| inverse ID/W (n=60) | 0.31% | 2.70% | 6.91% | 3% PASS |

Saturation subset (n=207): gm/ID p95 0.31%, ID p95 2.54%, gds/ID p95 4.38%.
Triode/edge (n=33) is the weak regime: gds/ID p95 13.1%, max 53% — do not
use LUT gds in triode for gain signoff; verify candidate OPs in ngspice.
Inverse abstentions 0/60.

## OTA operating-point sanity (typical, assumed Vds_or, LUT-only)
- PMOS input 120/2, 48 µA: Vsg≈0.995 V, gm/ID 7.95 /V, gm 382 µS, Vdsat 0.186 V
- NMOS fold A 50/2, 60 µA: Vgs≈0.831 V, gm/ID 9.49 /V, gm/gds 577
- NMOS fold B 200/8, 60 µA: Vgs≈0.825 V, gm/ID 9.16 /V, gm/gds 1087, fT 19 MHz
- NMOS cascode 40/4, 12 µA: Vgs≈0.762 V, gm/ID 11.98 /V

## Limits / not covered
Vsb≠0 (body effect only via gmbs/ID at Vsb=0), temperature, fs/sf corners,
noise/flicker, mismatch, layout parasitics, finger-width <2 µm effects,
silicon correlation. LUT sizes candidates; identical-condition ngspice
A/B/C remains the verification (Candidate C generation is a separate part).

## Files
- `scripts/characterize.py`, `scripts/lut_eval.py` (`predict`/`inverse_gm_id`),
  `scripts/validate_holdout.py`
- `data/lut_raw.csv` (40,986 rows), `data/lut_meta.json` (deck hashes),
  `data/holdout.json` (summary + all 240 records)
- `logs/characterize_v2.log`, `logs/holdout_v2.log`, `logs/ota_points.txt`
- `MANIFEST.sha256`
