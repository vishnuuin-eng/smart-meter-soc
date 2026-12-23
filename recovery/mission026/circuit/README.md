# Mission026 part1 — circuit integration (offline, 0 sims)

**Verdict: 4 integrated candidate decks built (FF hot/cold nominal parents ×
code 0/+14) with actual trim subcircuit calls, explicit pin mappings and
controls; extended static checker ALL PASS including 5/5 mutations rejected
individually. nb_trim_i real generator is MISSING — decks use a separate
labelled ideal fixture, INELIGIBLE for qualification. No simulator invoked,
nothing adopted, production NOT approved, no push/zip.**

## Decks (copies of parents, 116 → 404 lines each, +292/−4 diff lines)

| Deck | Parent | Code | sha256 |
|---|---|---:|---|
| `integrated_ff125_code0.spice` | core125_ff125_nom (temp=125) | 0 | `6a32fa643994293f9c7c9629f3d3514a3ebb5e5fe8dbba22a1e880787579dab2` |
| `integrated_ff125_codep14.spice` | core125_ff125_nom | +14 | `5ad6985a0dd4c0e70d7c5d68b3866d2ba3d9c485057ec7fe1954a49278ed4334` |
| `integrated_ffm40_code0.spice` | core125_ffm40_nom (temp=−40) | 0 | `2c30871a7e4e6b1af79a6959fd88c8608fe4701847f6ba3e4a1e897af3ab17ae` |
| `integrated_ffm40_codep14.spice` | core125_ffm40_nom | +14 | `cd7ceeebd5e2a26ccd8cce831e03393bff3d5f3acf8d6851e24ee6d5b1ea36be` |

Intentional changes only (machine-readable in `diffs.json`, recomputed by
checker): title/provenance hashes; `ota_chop` pin list += `nd1c nd2c`
(body devices unchanged — checker-verified vs parent); mission025
`trim_ref_shared`+`trim_dac_ota` inserted verbatim (136 devices);
`Xota … nd1c nd2c ota_chop`; actual calls
`Xtrimref vdd 0 pb_trim_p nb_trim_i dis_trim_b trim_ref_shared` and
`Xtrim vdd 0 nd1c nd2c pb_trim_p clampL clampR clampD selL0..30
selR0..30 selD0..30 trim_dac_ota` (vss pin → node 0); 97 control voltage
sources (clampL/R/D, dis_trim_b, selL/R/D0..30; external-decoder stand-in,
not a transistor decoder); 2-line ideal nb_trim_i fixture (ineligible);
`write` path → mission026/circuit/*.raw + trim signals. All other parent
top-level lines preserved exactly once (checker-enforced allowlist).

Code 0: selD all 3.6, clampL/R=3.6. Code +14: selL0..13 + selD14..30
3.6, clampR=3.6, nominal sink 224 nA from nd1c [P].

## Files
- `build_integrated.py` — deterministic builder (decks/inputs/diffs/controls).
- `inputs.json` — 8 input paths + sha256/bytes/lines. Parents:
  ff125 `ed018277…d2b1`, ffm40 `7a719a1e…a1b9a`; candidate
  `252538ad…f12`; uploaded checker `10a4bba8…7ed` (full hashes in json).
- `diffs.json` — per-deck parent/deck sha256, counts, intentional changes,
  full unified diff.
- `controls_all_codes.json` / `.md` — every legal code −31…+31 (sel
  bitstrings k0..30, clamps, dis_trim_b, nominal bus/sink currents [P])
  plus INVALID (forced code 0), RESET and DISABLED (dis_trim_b=0, all
  clamps on, selD on).
- `nb_trim_i_trace.md` — generator missing in both parents (no
  nb_trim_i/pb_trim_p/dis_trim_b, no bandgap; all parent biases ideal
  sources), rejected pb_fold_in tap, ideal fixture + replacement spec.
- `path_trace.md` / `.json` — pos +14 / neg −14 / zero / full ±31 /
  disabled paths, both chop phases (post-demod injection, sign [E/U]).
- `check_integrated_static.py` / `checker_output.txt` — extended checker.
- `uploaded_checker_output.txt` — uploaded `check_trim_paths.py` run with
  unmodified candidate path as only arg: PASS connectivity/pins/dimensions
  133+3 instances, gate areas 324.90/93.36 µm², 3/3 mutations REJECTED.
- `mutations/mutation_*.spice` (5) + `mutation_results.json` — preserved
  mutated decks, verdicts, reasons, hashes.

## Checker results (`checker_output.txt`, exit 0)
ALL PASS: inputs hashes (8), uploaded capture, 4 decks hierarchy+controls
(subckt sets/pins, ota_chop body unchanged, trim devices verbatim,
Xota/Xtrimref/Xtrim pin maps, parent-line preservation, control
one-hot/clamp interlock, bias-node incidence, fixture label), diffs
recompute, controls 63+3 states. WARN printed every run: nb_trim_i ideal
fixture INELIGIBLE.

### Mutation table (base integrated_ff125_codep14, each individually)
| # | Mutation | Verdict |
|---|---|---|
| m1 | uploaded-1: `Xtr_swL0 tru0 selL0 tr_busL→tr_busR` | REJECTED (device mismatch) |
| m2 | uploaded-2: `Xtr_mirL_out nd1c tr_busL→tr_busR` | REJECTED |
| m3 | uploaded-3: `Xtr_mirL_in tr_busL tr_busL→tr_busL tr_busR` | REJECTED |
| m4 | `Xtrim vdd 0 nd1c nd2c→nd2c nd1c` (swapped) | REJECTED (pin mapping) |
| m5 | ideal nb_trim_i fixture removed (missing bias driver) | REJECTED |

## Gaps / not claimed
1. **Real nb_trim_i generator missing**; fixture ineligible; disabled/
   reset not simulatable as-is (fixture fights Xref_off); tempco/startup/
   POR/sharing ×3/×6 unqualified. See nb_trim_i_trace.md §4.
2. Decoder/register is ideal voltage sources; no transistor decoder,
   make-before-break sequencing, storage/parity, or cal_mode gating.
3. 0 sims: D transfer/sign s, LSB, leakage, ripple/excursion, settling,
   mismatch/MC all unmeasured in integrated form; currents nominal [P].
4. Only code 0/+14 decks; −14/±31/disabled are control vectors + traces.
5. Area/power/fit unchanged from mission025 (324.9 µm² gate/OTA,
   7.936 µA/OTA + 4.096 µA ref nominal); no layout, no fit claim.
6. Parent decks themselves use ideal bias/clock sources; integration
   does not qualify them either.
