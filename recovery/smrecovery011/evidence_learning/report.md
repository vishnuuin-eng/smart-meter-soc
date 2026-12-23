# SM-RECOVERY-011 — learning/sensor/blocker workstream

Analytic + gate work only: **0 sims**, no push, writes only in this
directory. Heads at task start: smart `c1d6385`, AEIC `a05a8f87`.
Owner decision applied: **20 mVpk / 85 dB target preserved** (not
relaxed, not re-raised). Production NOT approved; reserved gates
untouched. Product FAILs unchanged; 12 parents still open.

## 1. Sensor-to-ADC requirements (`sensor_adc_requirements.py/.json`)

Assumptions: 230 V 10(60) A (Ib=10 A, Imax=60 A), 500 µΩ shunt
(1.80 W at Imax), ADC FS 400 mVpk, usable ≤320 mVpk, downstream
noise 3.25 µVrms, PGA input-noise max **0.683679 µVrms**.
Currents are Arms unless marked Apk (010's "28.3 A" ambiguity
corrected): Vpk = √2·Irms·Rsh, sensitivity **0.7071 mVpk/Arms**, so
**20 mVpk = 28.28 Arms (40.0 Apk) = 2.83 Ib**, 42.43 mVpk at Imax.

| point | Arms | AFE in mVpk | PGA×8 out mVpk (%FS) | gain to 20/201 mVpk | nd max µVrms for 85 dB here | SNDR if nd=3.25 µV |
|---|---:|---:|---:|---:|---:|---:|
| 0.004Ib starting | 0.04 | 0.028 | 0.23 (0.06%) | 707 / 7106 | 0.0011 | 15.8 dB |
| 0.05Ib | 0.5 | 0.354 | 2.83 (0.71%) | 56.6 / 569 | 0.0141 | 37.7 |
| 0.1Ib | 1 | 0.707 | 5.66 (1.4%) | 28.3 / 284 | 0.0281 | 43.7 |
| 0.5Ib | 5 | 3.54 | 28.3 (7.1%) | 5.66 / 56.8 | 0.141 | 57.7 |
| Ib | 10 | 7.07 | 56.6 (14.1%) | 2.83 / 28.4 | 0.281 | 63.7 |
| 2Ib | 20 | 14.14 | 113 (28.3%) | 1.41 / 14.2 | 0.562 | 69.8 |
| **20 mVpk point** | **28.28** | **20.0** | **160 (40%)** | **1 / 10.05** | **0.7953** | **72.8** |
| Imax=6Ib | 60 | 42.43 | 339 (84.9%) | 0.47 / 4.74 | 1.687 | 79.3 |

Gain ranges / requirements derived:

- **Current channel: fixed PGA ×8, one range** covers 0.04–60 A
  (63.5 dB). ×8 out at Imax = 339 mVpk = 0.85 FS — crest-factor
  headroom only **1.18×**; harmonics/crest at Imax unbudgeted (flag).
  Gain-1 bypass never needed on shunt scaling.
- **Gain ×4 cannot meet the preserved target**: downstream
  3.25/4 = 0.8125 µV > total budget 0.7953 µV, even with a noiseless
  PGA. Min gain vs PGA noise: 4.09 (nd=0), 5.27 (0.5 µV), 8.0
  (0.683679 µV). ×8 is effectively forced by the target + downstream
  floor.
- **Voltage channel: gain 1**, divider 1618:1 → 201 mVpk @230 Vrms,
  231 mVpk @1.15Un (0.58 FS, 1.73× headroom).
- Optional ×32/×64 low-current range (<~2 A) would add 12/18 dB
  low-current SNDR but is **not required for energy** (below); only
  for a low-current waveform/THD spec if one is imposed. Cost:
  switching, per-range cal, area — not booked.
- **Scaling conflict in tree (must freeze):** OPTION_A assumes
  5.333 mVpk/Arms (20 mVpk = 3.75 Arms, Imax 320 mVpk @gain1) vs
  shunt 0.7071 (20 mVpk = 28.28 Arms, gain8). The 20 mVpk/85 dB and
  nd ≤0.7953 µVrms requirements are AFE-input invariants; every
  current-referred claim depends on the unselected sensor. Recorded
  in the register under ADC-20MV/METROLOGY, not as a new child.

### Is 20 mVpk/85 dB needed for Class-1 energy accuracy? No (analytic) — preserved anyway

Separate the two quantities:

- **R-SNDR (waveform):** 85 dB/500 Hz at 20 mVpk ⇔ total nd ≤
  0.7953 µVrms ⇔ relative noise 0.0056% instantaneous. Today's
  downstream floor alone (3.25 µV) ceilings at 72.8 dB there.
- **R-EN (energy):** uncorrelated noise averages as 1/√(2BT) and
  1/PF. 1σ energy-noise error even at the 3.25 µV floor:
  0.05Ib/PF0.5/1 s = **0.082%**, 10 s = 0.026%; Ib/PF0.5/1 s =
  0.0041%; 20 mVpk point = 0.0015%. All ≪ nominal Class-1 ±1% and
  the internal proposed 0.5% (licensed IS 16444/IEC limits still TBD,
  no compliance claim). Worst-case coherent-distortion bound:
  0.0056% @85 dB, 0.023% @72.8 dB — also small.
- Energy accuracy is dominated by systematics SNDR does not bound:
  bandgap TC (0.203% in 009 R-EN, largest item), sensor phase
  residual, gain drift, offset/creep. Starting/creep are governed by
  the absolute offset+noise floor at 28 µVpk signal, not SNDR at
  28 A. **85 dB is therefore neither necessary (for energy) nor
  sufficient (for Class 1).** It is required only by a
  waveform/THD/harmonic spec at 20 mVpk — and by the owner's
  preserved design target, which this analysis does not relax.

## 2. R1–R5 integrated as a gate (`gate.py`, vendored `rules.py`)

`rules.py` copied byte-identical from 010 (sha256 `f7c4b496…`, its
13/13 tests re-run OK) so 011 is self-contained. `gate.py` modes:
`--presim plan.json` (chop claim R1, PGA Rf R2, ledger R4, register
R5, image R3; absent input = counted SKIP, never silent PASS),
`--precommit file…` (dispatches register/ledger/adc_budget/hex),
`--artifacts` (retrospective + controls, metrics). Exit 1 on DEFECT
(in artifacts mode: on false positive or missed control).

Run on 009/010/011 artifacts + 7 new negative controls + 9 clean
controls (`gate_run.log`, `gate_results.json`): **22 checks, 9 PASS,
13 DEFECT, 0 SKIP** in artifacts mode.

| metric | result |
|---|---|
| Known 009 defects detected | **6/6** (009 register mixed counts R5; ledger low/nominal/high roll-ups +3.874/+36.886/+65.493 kµm² R4; pre-fix hex rotated pad R3; pseudo-Rf 1.228 µV > 0.683679 µV R2, needs Rf ≥323 GΩ for budget) |
| New negative controls caught | **7/7** (R1 signal-dependent claim, R1 claim w/o ablation, R2 1 MΩ false-pass trap, R2 500 GΩ/Cf0.5p vs 0.25 µV, R3 rotated pad len 9987, R4 double-count ledger, R5 corrupted open_parents 12→11) |
| False positives on clean | **0/9** (009 adc_budget arithmetic, 009 chop diagnosis, 010+011 registers, post-fix hex, 4 synthetic clean controls) |
| Sims run by gate | 0 |
| Sims avoided | **UNKNOWN** — retrospective detection only; no prospective trial, no saving claimed |
| CPA | **UNKNOWN** — no cost-per-accepted-outcome baseline; engineer-time saved per defect class unmeasured |

Own gate bug caught and fixed during the run: first `--artifacts`
pass false-positived the post-fix `tb/soc_fw.hex` (1/9) because the
parser read $readmemh word tokens byte-wise instead of as
little-endian word values; fixed, re-run 0/9, pre-fix hex still
flagged (pad word `00001300`). This is exactly the false-positive
class the prospective protocol must keep counting.

Prospective protocol (in `gate_results.json`): run `--presim` on
every planned sim batch and `--precommit` on every staged artifact
next mission; count pre-caught defects, same-class late defects
(target 0), false positives blocking clean work, and sims in stopped
batches. Only then estimate sims avoided / CPA.

Tests: `test_gate.py` 8/8 OK (`tests.log`) incl. presim clean/defective
plans, precommit dispatch, shunt mapping, budget arithmetic
(hypot(0.683679, 3.25/8)=0.795271), energy averaging law.

## 3. Blocker register (`BLOCKER_REGISTER.json`, JSON valid)

12 parents, counts machine-checked by R5 gate: start 12 + new 0 −
retired 0 = **open 12**; children 1 open (pseudo-Rf) + 2 corrected
(HEX pad, pack tail). No parent retired/regraded — this workstream
adds analytic/gate evidence only. Updates vs 010: ADC-20MV criterion
now "OWNER-PRESERVED" with sensor mapping, scaling conflict, gain-4
impossibility and energy-separation recorded; METROLOGY measured/next
updated likewise. Scaling conflict deliberately not a new child (avoid
double-count across parallel 011 workstreams; parent may promote).

## Files
`report.md`, `sensor_adc_requirements.py/.json`, `gate.py`,
`gate_results.json`, `gate_run.log`, `rules.py` (vendored 010),
`test_gate.py`, `tests.log` (8/8), `BLOCKER_REGISTER.json`. No push.
