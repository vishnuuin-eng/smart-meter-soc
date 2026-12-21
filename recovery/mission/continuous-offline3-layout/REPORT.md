# Offline slice 3 — σ variance split (extracted), PDK guard/well rules, baseline record

**Offline only. No live sim/MC/ngspice, no layout, no DRC/LVS/PEX,
no push, NO FIT CLAIM, no adoption/signoff claim.**
Context: smart `003f770`, AEIC `8173315`; B151/A2 207 NOT approved.
Labels: [M] measured/file-verified · [E] estimate · [P] proposal/
sensitivity · [U] unknown. Units kµm² unless stated.
Inputs: `../continuous-mc-contract/LAYOUT_IP_NEXT.md`,
`../continuous-offline2-layout/REPORT.md`,
`../continuous-reg-cold-exec/` (results.json + 120 MC logs, read-only),
local PDK `~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/`.
Deliverables: this report · `BASELINE_RECORD_DRAFT.md` ·
`sigma_split.py` + `test_sigma_split.py` (32 tests, all pass,
plain python3) · `results.json` (generated) · `MANIFEST.sha256`.

**FAILs retained, unchanged:** REG C05 deterministic PASS cold
432.5 µV but MC FAIL (offset-dominated; tt σ 0.720 > 0.70 mV,
cold SC max60 1640 µV, mean+3σ 1814 µV vs 500); fnoicor=1
SNDR ≈78.8 dB FAIL; 20 mV ≈67.9 dB FAIL; AFE R0 396.9 vs 330
keepout, fit unproven; F5 preferred research, candB fallback,
adoption HOLD; DRT, flicker, RTL freeze, KLayout, RD-012,
3-hourly job gates untouched.

## 1. σ variance split — extracted from existing MC files [M/E]

Data was sufficient — no new MC needed. Each of the 120 Phase-4
draws (60 tt + 60 cold) saved an ngspice `show all` OP dump in
`continuous-reg-cold-exec/logs/p4_C05_mc_{tt,cold}_drawNN.log`
with per-device `delvto`/`mulu0`/`gm`; `results.json` holds the
per-draw `offset_mv` (= follower v(out)−1.65 [M, cold.py:152]).
OLS of offset on grouped pair differentials (Δdelvto mV,
Δmulu0 ‰) for input/fold/n-cascode/p-mirror-cascode/
p-mirror-source (`sigma_split.py`):

| Group | tt share (alloc / norm-raw) | cold share (alloc / norm-raw) | β_dV tt / cold | Δdelvto sd tt / cold (mV) |
|---|---|---|---|---|
| **input mp1/mp2** | **64.7% / 59.3%** | **60.3% / 61.2%** | −1.543 / −1.539 | 0.424 / 0.452 |
| **fold mnf1/mnf2** | **17.4% / 24.9%** | **25.5% / 22.6%** | −1.571 / −1.774 | 0.268 / 0.237 |
| **p-mirror source mpref/mpout** | **18.0% / 15.8%** | **14.2% / 16.3%** | −0.362 / −0.450 | 0.932 / 0.797 |
| n-cascode mnc1/mnc2 | −0.0% / 0.0% | −0.0% / 0.0% | −0.006 / +0.002 | 0.505 / 0.494 |
| p-mirror cascode mpc1/mpc2 | −0.0% / 0.0% | −0.1% / 0.0% | +0.000 / +0.001 | 0.306 / 0.296 |

Model quality [M]: R² = 0.99990 both conditions, LOO R² 0.99983/
0.99985, residual σ 7.2/9.5 µV; intercept tt −0.002 mV, cold
−0.663 mV = the known deterministic systematic [M] — the
regression separates systematic from random exactly as recorded.
Alloc share = β·cov(x,ŷ)/var(y) (sums to R², sample decomposition);
norm-raw = var(βx) normalised (population estimate under
independent device draws [E]); jackknife SE on alloc shares
±3.8–8.3 pt (n=60). Δmulu0 terms contribute ≤0.5% raw variance —
offset is delvto-dominated in this model [M].

Validation [M]: β ratios track gm ratios from the same logs —
fold/input β 1.02 (tt) / 1.15 (cold) vs gm_fold/gm_in 428/417 =
1.03 / 511/436 = 1.17; mirror-source/input β 0.235 / 0.292 vs
gm_mpref/gm_in 96/417 = 0.230 / 126/436 = 0.290. Cascode β≈0 as
theory predicts. The absolute β_input ≈ −1.54 (not −1) is
unexplained [U] — `delvto` apparently is not the full effective
Vth mismatch in this model setup; shares/ratios are unaffected,
but do not use β as a Pelgrom A_VT extraction.

**Consequences for LAYOUT_IP_NEXT §1.2** (f_input ≈ 0.60 [E],
not 1.0 and not ≤0.5): WL multiplier to target σ_tt from 0.720:

| Scale set (variance fraction) | →0.70 (T1) | →0.61 (T2) | →0.50 | →0.40 |
|---|---:|---:|---:|---:|
| input only (f≈0.60) | ×1.10 | ×1.92 | ×8.2 | unreachable (floor 0.46) |
| input+fold (f≈0.84) | ×1.07 | ×1.51 | ×2.61 | ×5.66 |
| input+fold+mirror-src (f≈1.00) | ×1.06 | ×1.39 | ×2.07 | ×3.24 |

So T1 stays cheap any way; T2 by input alone costs ×1.92 WL
(not ×1.39), input+fold ×1.51, all-three ×1.39. Mirror-source
devices (mpref/mpout, 30/2 µm each [M decks]) are the cheapest
third lever — small gate, 16% of variance. T3 cold contract
remains unclosable by sizing (σ_needed ≈0.034 mV, prior slice)
— unchanged, owner contract decision. Caveats: C05 bias only
(F5/candB split [U], same OTA core [E] similar); schematic MC,
extracted/layout σ still [U]; n=60 share uncertainty ±~5–8 pt;
resizing is a schematic change requiring OP/SC/PM/SNDR
re-verification under a future approved budget — none spent here.

## 2. PDK guard/well/latch-up/triple-well rules — extracted locally

Source [M]: open PDK gf180mcuD KLayout DRC rule decks
(`libs.tech/klayout/tech/drc/rule_decks/{comp,nwell,dnwell,
lvpwell,guard_ring,dualgate,esd}.rb`, open_pdks 354ca96).
These are open-PDK encodings, **not foundry signoff rules**;
LV vs MV column applicability to 3.3 V devices is [U] from these
files alone — both values given, confirm against the foundry
layout manual before drawing. Interface cost sensitivity [P]:
1 µm of separation across the 180 µm usable strip = 0.18 kµm².

| Rule [M] | Value | Layout consequence |
|---|---|---|
| NW.2a n-well space, equipotential (merge below) | 0.6 LV / 0.74 MV µm | same-potential wells (e.g. OTA PMOS @AVDD) merge cheaply |
| NW.2b n-well space, different potential | 1.4 / 1.7 µm | per separate-potential well interface: 0.25–0.31 kµm²/strip crossing |
| NW.1a min n-well width | 0.86 µm | — |
| DF.4c n-well overlap of PCOMP | 0.43 / 0.6 µm | PMOS-to-well-edge keepout inside OTA cell |
| DF.4d n-well overlap of NCOMP (well tap) | 0.12 / 0.16 µm | tap ring width driver |
| DF.16 n-well to NCOMP outside well | 0.43 / 0.6 µm | PMOS well to NMOS active |
| DF.17 n-well to PCOMP outside well | 0.12 / 0.16 µm | well to substrate tap |
| DF.13 max n-well tap distance from PCOMP in well | 20 LV / 15 MV µm | **latch-up tap density**: tap at least every 15–20 µm along PMOS arrays |
| DF.14 max substrate tap distance from NCOMP | 20 / 15 µm | same for NMOS/substrate; sets guard/tap ring pitch, inside OTA multiplier |
| DF.3a COMP space | 0.28 / 0.36 µm | dummy/active pitch floor |
| DN.1 min DNWELL width | 1.7 µm | triple-well island floor |
| DN.2a DNWELL space equipotential (merge below) | 2.5 µm | one shared DNWELL island for all isolated NMOS is far cheaper than per-block |
| DN.2b DNWELL space different potential | 5.42 µm | 0.98 kµm² per strip crossing — avoid split-potential islands in-strip |
| DN.3 each DNWELL surrounded by PCOMP guard ring tied to substrate | mandatory | triple-well always pays a substrate guard ring + DF.18/19 spacing |
| DF.18 DNWELL to PCOMP outside | 2.5 µm | island-to-guard/tap |
| DF.19 DNWELL to NCOMP outside | 3.2 / 3.28 µm | island to plain NMOS: 0.58 kµm²/crossing |
| NW.3 n-well to DNWELL space | 3.1 µm | PMOS well vs triple-well island |
| NW.5 DNWELL encloses n-well | 0.5 µm | PMOS-in-DNWELL option |
| LPW.3 DNWELL encloses LVPWELL | 2.5 µm | isolated NMOS well inside island — perimeter tax |
| LPW.2a LVPWELL space in DNWELL, diff. potential | 1.4 / 1.7 µm | separate isolated domains inside one island |
| LPW.11 LVPWELL (outside DNWELL) to DNWELL | 1.5 µm | — |
| DF.4e DNWELL overlap of PCOMP | 0.93 / 1.1 µm | — |
| GR.1–GR.11 GUARD_RING_MK | 10 µm separation, 12 µm metal, 16 µm PCOMP | **scribe/prime-die guard ring, NOT analog block guard** — do not apply to AFE blocks |
| ESD.1–ESD.10 | implant w 0.6, space to NCOMP 0.6 µm etc. | IO/ESD ring only; AFE-internal ESD [U] |

Checklist status: guard/well/latch-up/triple-well numeric rules
above are extracted [M]; still to extract/confirm before layout
(owner/KLayout gate): (a) LV-vs-MV applicability for pfet/nfet
_03v3; (b) foundry-manual latch-up rules beyond tap distance
(DF.15a/b are explicitly "not a DRC check" [M] — the real
latch-up spacing/trigger rules live in the manual, not the deck);
(c) analog matching rules (dummy/CC) — not in DRC decks, remain
PRIMITIVE_QUAL_MATRIX intent; (d) density/dummy-fill (density.rb,
dummy_*.rb) impact on cap arrays; (e) antenna/metal rules for
nb/pb star. O5 guard-sharing saving (8–30 [E]) is bounded by
DF.13/14 tap pitch + NW.2b/DN.2b interfaces: sharing one
equipotential well/guard system is rule-cheap (0.6 µm merge),
splitting potentials or DNWELL islands in-strip is not
(1.4–5.42 µm per crossing) — O5 remains [E], not booked.

## 3. Baseline-record draft

`BASELINE_RECORD_DRAFT.md` — fillable D1 resistor type /
D2 bias-row contents / D3 overlap A/B/C (or OVL-0/25/45/50) /
D4 coupled records, each with quantified swing (≤50.0 total
ambiguity [M arithmetic, offline2 §3]; every named nominal
variant still exceeds the keepout — smallest gap +27.20 at
OVL-50 — so signing a baseline cannot manufacture fit).
Unsigned; parent records any signature into CURRENT_STATE.

## 4. What this slice does / does not settle

Settled: σ split extracted from existing files (input ~60%,
fold ~23–25%, mirror-source ~16%, cascodes ~0%; R² 0.9999,
gm-ratio validated) — §1.2 f-caveat retired to f≈0.60 [E];
T2 sizing repriced (input-only ×1.92, input+fold ×1.51,
all-three ×1.39 WL); PDK guard/well/triple-well numbers
extracted with scribe-vs-analog guard distinction; baseline
form ready for signature. Not settled: β≈1.54 mechanism [U];
F5/candB split; extracted σ; LV/MV + foundry latch-up manual
rules; any [U] block area; fit — **not claimed**.
Next offline-safe: D-31 spectrum assumption register; density/
dummy-fill rule extraction; mirror-source resize sensitivity
paperwork (no live budget).
