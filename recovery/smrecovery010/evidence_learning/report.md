# SM-RECOVERY-010 — evidence/learning workstream

Offline only: 0 sims, no push, writes only in this directory. Bases:
`smrecovery009/` + `smrecovery008/BLOCKER_REGISTER.json`. Product FAILs
unchanged; production NOT approved; reserved gates untouched.

## 1. Staged-009 completeness verification

`smrecovery009/` alone is **not self-contained** for the firmware fix;
the corrected sources live in the project tree and in
`smrecovery009_stage/` (83 files), hash-identical to the tree.
Manifest: 77 entries, all `sha256sum -c` OK; the only unlisted file is
`MANIFEST.sha256` itself. Stage copy of the recovery dir is
byte-identical (`diff -rq` clean) and its manifest also verifies.

| Required item | In `smrecovery009/` | Actual location(s) in project tree |
|---|---|---|
| `imem_image.py` (new) | **MISSING** | `meter/fw/imem_image.py` = `smrecovery009_stage/fw/imem_image.py` (sha256 `677ce927…`) |
| `make_imem_hex.py` (new) | **MISSING** | `meter/fw/make_imem_hex.py` = stage copy (`b5d0a0a8…`) |
| corrected `pack_boot_image.py` | **MISSING** (only `fw/original/` pre-fix, `1ad063c6…`) | `meter/fw/pack_boot_image.py` = stage copy (`0b90820e…`) |
| corrected `build_soc_fw.sh` | **MISSING** (only `fw/original/`, `1575de1b…`) | `meter/fw/build_soc_fw.sh` = stage copy (`8d5a8027…`) |
| corrected `soc_fw.hex` | **MISSING** (only `fw/original/`, `1415dc6f…`) | `meter/tb/soc_fw.hex` = `smrecovery009_stage/tb/soc_fw.hex` (`3522bc01…`, matches fw report) |
| FW regression | present: `fw/test_imem_image.py`, `fw/reproduce_hex_defect.py`, `fw/bias_valid_gate.v`+tb, `fw/results/` 9 logs (11/11, 27/27, tb_soc_fw PASS) | tb source itself not staged: `meter/tb/tb_soc_fw.v`; `meter/fw/soc_fw.bin` (unchanged input) not staged |
| analog scripts/decks | present: `analog/scripts/run_screen.py`, 18 decks + 18 logs, `ledger.json` (24 sims — 6 are reruns of same deck names, hence 18 unique), 6 `results*.json`, report | — |
| placement | present: `physical/placement.py`, coordinates json/csv, svg, ledger, experiment matrix, report | — |
| blocker register | present: `BLOCKER_REGISTER.json`, `CHECKPOINT.md`, `adc_budget.json`, `validate.py` | — |

**Consequence:** anyone checking out only `smrecovery009/` gets the
pre-fix FW originals and cannot rebuild the corrected hex. The stage
tree (`smrecovery009_stage/{fw,tb,recovery/smrecovery009}`) is the
complete unit; the parent should push/stage that, not the recovery dir
alone. Also still open from 009 fw report: full FW rebuild identity
check (pinned clang) not done — hex was regenerated from unchanged bin.

## 2. Updated 12-blocker register (`BLOCKER_REGISTER.json`)

All 12 parents carried with 009 status/measured/next unchanged — this
workstream produced no product evidence to retire or regrade any
parent. Parent/child arithmetic is now explicit and machine-checked
(rule R5):

- Parents: start 12 + new 0 − retired 0 = **open 12**.
- Children (3 rows): `ADC-20MV.PSEUDO-RF` **open FAIL**;
  `FW-MEM.HEX-PAD` **corrected**; `FW-MEM.PACK-TAIL` **corrected**.
  Open children 1, corrected children 2.
- 009's `{start12, new2, corrected1, open12}` mixed levels: the "new 2"
  were children (pseudo-Rf, pack-tail) and "corrected 1" was the HEX
  child; the pack-tail correction itself went uncounted. A corrected
  child never retires its parent (FW-MEM stays CONDITIONAL_PASS on the
  811 B reserve failure; ADC-20MV stays FAIL).

## 3. AEIC learning: reusable rules as executable regressions

`rules.py` + `test_rules.py` (13 tests, `tests.log`: **OK**). Every
rule is tested on (a) 009 regression values, (b) an independent
synthetic/parameter variant, (c) negative controls that must not
trigger. Capability records + A/B draft in `capability_records.json`.

- **R1 chop charge/settling** — `diagnose_chop_error`: signal-
  independent + chop-off-clean + Ron/Cl/stiff-bias-insensitive +
  bias-sensitive ⇒ `CHOP_CHARGE_SETTLING`; refuses diagnosis without
  zero-signal/chop-off ablation (`INSUFFICIENT_EVIDENCE`). Plus
  settling budget `half_period ≥ tau·ln(step/budget)` and bias-factor
  cost (weak/strong inversion exponent). Variant: −2100 µV synthetic
  pattern, fchop 51.2 kHz budget. Limits: thresholds heuristic from
  one ablation set; ideal switches, MOS injection unmodelled.
- **R2 unchopped Rf noise** — exact baseband integral of feedback
  pseudo-R noise (009: 100 GΩ/Cf 1 p/gain 8/40–500 Hz ⇒ 1.23 µV >
  0.684 µV budget; ≥2.4 TΩ for 0.25 µV) + `rf_min_for_budget` +
  `rf_dc_ok`. Variant Cf 2 p/gain 4/10–1000 Hz/398 K checked against
  numeric integration. **Own tests caught a real flaw:** noise vs Rf
  is non-monotonic — 1 MΩ passes noise (0.345 µV) but collapses DC
  gain; solver now searches only the DC-valid region. Lesson recorded
  in code: a noise-only solver false-passes.
- **R3 image padding** — align partial word first (`13 00…`), then
  whole NOP words; `audit_padded_image` flags the pre-fix algorithm,
  the byte-stream attempt, and the `13 13` pack tail. Variants: sizes
  256/4096/24576, lengths 0–64 + edges, random contents.
- **R4 area-ledger audit** — roll-up must equal Σrows×(1+routing);
  reproduces 396.886 kµm², 36.886 k defect vs stated 360 k, 84.3%
  overlap needed for keepout, subtotal 317.509 k > usable 297 k ⇒
  accounting cannot fit. Honest-fit variant passes; double-count
  variant flagged. Audits arithmetic only — [E]/[U] rows unproven.
- **R5 blocker arithmetic** — parent/child separation, validated on
  the 010 register, a synthetic register, and a corrupted-count
  negative control.

**A/B outcomes (draft, in capability_records.json):** A = 009 as-run
(defects found late/by audit), B = rules applied retrospectively +
synthetic variants. Not a controlled prospective trial; no time/cost
saving claimed. Prospective test would be: run R1–R5 as pre-sim/
pre-push gates on the next mission and count late-found defects of
these classes (target zero) vs gate false-positives.

## Files
`report.md`, `BLOCKER_REGISTER.json`, `rules.py`, `test_rules.py`,
`tests.log` (13/13 OK), `capability_records.json`. No push.
