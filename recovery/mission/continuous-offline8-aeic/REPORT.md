# Offline8-C — AEIC intelligence deepening (coverage audit + adversarial fences + CPA/TTVD v0.2)

**Offline only. 0 live/ngspice/MC, no registry/production/state mutation, no
push. RD-012 HOLD, Python3.13 owner-PC blocked, OP-47 unresolved, B177/
policyC unapproved — all unchanged.** Labels [M] file-verified count ·
[E] curated mapping/score · [S] synthetic · [P] proposal · [U] unknown.
Deliverables: this report · `coverage_audit.py`→`coverage.json` ·
`fence_guard.py` (fix in this dir only) · `cpa_telemetry_v2.py` ·
`run_offline8.py`→`results.json`+`telemetry_sample_v2.jsonl` ·
`test_offline8.py` **15/15 pass** (py3.12 stdlib) · `proposal.json` ·
`MANIFEST.sha256`. FAILs retained: fnoicor=1, 20 mV, REG C05 MC, adoption
HOLD. Headline CPA **UNKNOWN**, TTVD **UNKNOWN (right-censored)**.

## 1. Registry coverage audit vs product IP backlog [M counts / E map]

Registry = **36 eq**: amplifier 22, adc 5, sram 4, power 3, reference 1,
clock 1 — i.e. 61% amplifier, and 17/36 are the CP008 folded-cascode set.
118 inputs, derivatives **80/118**; no derivative: `leeson_phase_noise`,
`quantization_snr_db`; 14 eq partial (worst fc_total_offset_sigma 4/10,
fc_flicker_noise_density 5/10, charge_pump_output 1/5). RD009 prototypes:
116 public defs, **98 unregistered** by name-match — most are low-product-
relevance (SRAM 28, buck/PLL/CTLE), so raw count overstates usable depth;
the relevant unregistered subset is two-stage Miller (gain/poles/PM/slew in
`eq_amp.py`, only `two_stage_gbw` registered — a platform gap vs the
SMIC180 MVP) plus GAP/LDO/RTC/POR candidates. GAP specs: 15 IDs
(SW/BG/CMP ×5), 10 implemented UNREGISTERED, 5 abstain-by-absence.

20 product/platform families mapped in `coverage.json` (score [E] =
criticality+gap+readiness, ranking aid only). **Zero registered coverage:**
switch/level-shifter (D-27), comparator, chop/AZ/CDS, Vcm/DAC ref buffer,
POR, temp sensor, LCD/relay/tamper drivers, layout-parasitic, LUT-extension.
Top ranked: comparator 12; chop/switch/two-stage-Miller/LUT-ext/POR 11;
bandgap-bias (only `bandgap_vref`+`thermal_voltage` for BG-01..05) and
ref-buffer 10; SC/dxmax (3 registered + dxmax/triple UNREG) 9. FC-OTA is
the only deep family (20 mapped eq). Conclusion: AEIC intelligence is
deep-and-narrow (one OTA topology); the next registration value is not
more OTA equations but comparator/switch/bandgap-bias sets — each blocked
on design/measurement inputs [U], not on equation forms, which mostly
already exist UNREGISTERED. Registration order in `proposal.json` [P],
no budget approved or spent.

## 2. Adversarial abstention/fence expansion — failing-first, guard copy

Registry sweep: 36 eq × every input × {NaN,±inf,bool,str,None,0,−1,±1e308,
subnormal}×{Quantity,bare} + wrong-unit/missing/extra = **2,950 cases**.
Unguarded: 2,878 abstain, **72 accepted, 0 other-crashes** — nonfinite/
bool/type/unit fences are solid. The 72 are the finding: **107/118 inputs
have no hi fence** (11 both-bounds, 1 no bounds: `bandgap_vref.vbe_v`), so
1e308 is accepted (intrinsic_gain ro=1e308 → gain 1e305; pelgrom → σ=3e307 V;
vbe=−1 V → Vref −0.46 V). Mathematically consistent, physically absurd —
an optimizer/router exploiting these gets no abstention signal. Prior
evaluators, same probe class (`results.json:leak_cases`, all ACCEPTED
unguarded): dxmax extra-kw silently ignored; Vos_sys=+100 V/Vos_rand=−100 V
cancelling passes (fence is on total only) returning dxmax=10 µV with
±6.7e7 µV separated terms; mutated-frozen-Q NaN returns NaN result;
triple-gate extra-kw ignored, k_sigma=1e308 → inf gate value, σ=1e6 V
accepted; sensitivity `budget=NaN` and `trust=NaN` accepted (NaN
comparisons are False; trust-NaN burns 9 evals, no progress).

Fix, **only in this dir** (`fence_guard.py`, registry untouched): exact-kw
sets, call-time finite/non-bool revalidation (mutation-proof), individual
|Vos|≤2.5 mV / σ≤10 mV / k≤10 ceilings, int budget, and a wide [P]
per-unit plausibility envelope (10–1000× product scale, owner to freeze —
explicitly not a spec and not a registry fence). Guarded sweep: 2,922
abstain, **28 accepted — all enumerated zero-contributor terms** (noise/
offset sums with a 0 contributor, legit), 0 absurd-magnitude; base points
**36/36 pass** through guard. All 8 dxmax/triple/sensitivity leak cases
now abstain with typed codes. Residual [P] decision: degenerate zeros
(vdsat=0, vbe→0 now fenced) — envelope values are the owner's to freeze
before any router use; until then guard is a safety wrapper, not evidence
the registry fences are sufficient.

## 3. CPA + time-to-valid-design telemetry v0.2 [S example, headline UNKNOWN]

v0.1 holes found adversarially (all ACCEPTED in v0.1): `n_false_accept=99`
with 1 candidate; bool evals (`True==1` accounting) and bool `n_reuse`;
FAIL verdict with `n_verified_valid=1`; heterogeneous cost units summed
into CPA 5.0 (the continuous-next defect, unenforced). v0.2
(`cpa_telemetry_v2.py`) closes all: bool-rejecting int checks,
false-accept≤candidates, verdict/valid consistency, common `cost_unit`
enforced per component (heterogeneous → CPA null + named reason, never a
number). New TTVD: `valid_reached` (ttvd_s + phase_s must reconcile,
clock_basis declares blocked-time treatment, human/agent/compute/blocked
split) vs `censored` (censored_at_s lower bound, carrying a ttvd_s number
is invalid). Worked example **[S] only**: CPA_S=(4000/4+3000+2000+5000+
1000)/2=**6000 INR_synthetic**, TTVD_S=**12,600 s active** — invented
numbers, `cpa_basis=synthetic_illustrative` enforced. Real headline
record: CPA null, TTVD null/censored, 8 named unknown reasons (human time
unrecorded, n_verified_valid=0, costs unknown). Making either statable
needs owner decisions: human-time capture workflow, common cost unit +
rates, TTVD clock basis (incl/excl blocked-on-owner time — material here,
gates dominate wall time), and a first verified-valid design.

## Owner inputs / proposals (none approved, 0 spent)
1. Freeze [P] plausibility envelope (or direct registry hi-fences in a
   future RD slice) before router/optimizer use of registry+dxmax/triple.
2. Registration order pick: comparator vs switch vs bandgap-bias first
   (all need live budgets; caps in prior GAP contracts, not re-proposed).
3. CPA/TTVD: human-time capture + cost unit/rates + clock basis.
4. Unchanged gates: B177/policyC, flicker policy, RD-012, py3.13, OP-47.
