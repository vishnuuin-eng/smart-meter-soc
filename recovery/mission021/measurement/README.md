# Mission021 child B — measurement / decision

Zero simulations. Synthetic traces/raw only. Frozen 016–020 files
untouched (read-only imports/hashing; bytecode writing suppressed
with `python3 -B` / `PYTHONDONTWRITEBYTECODE=1`). Writes only in
`mission021/measurement/`.

## Files

- `reference021.py` — frozen-hash verification plus an independent
  signed-D reference. It does not import the Mission020 extractor
  and does not reuse its sign constant: expected step signs are
  derived from Vin phase (2.05 V even / 1.25 V odd, Vcm 1.65 V) and
  the flipped-capacitor gain +(Cs/Cf) = +0.5. Recomputes 12 samples
  at `n*1220.7031 + 1140` ns (n=0..11), 8 residuals, 4 pair
  averages, signed D (µV). Fail-closed on polarity mismatch — the
  Mission019 parity-flip exception is rejected (POLARITY.md §5).
- `decision021.py` — reproduction vs circuit-gate decision, kept
  separate. Stored (producer-rounded) targets
  −572.86/−548.01/+38.09/+86.84 µV and pair-mean targets
  −572.86/−548.0125/+38.09/+86.835 µV are both recorded; the
  reproduction basis is the pair mean (BASELINE_REQUEST020
  acceptance target) with `repro_vs_stored` reported alongside, so
  the seed-109 rounding offset (0.0025/0.005 µV) is explicit at
  the inclusive ±5 µV edges. Hot (ff125) reproduction additionally
  requires |D| > 500 µV. Circuit gate is |D| ≤ 500 µV, both signs.
  D = −572.86 µV is therefore reproduction PASS + circuit FAIL.
  `qualified` is always False; synthetic is unqualified by
  construction and four seen seeds cannot qualify live either.
  Edge comparisons use Decimal so ±5/±500 boundaries are exact.
- `test_measurement021.py` — 21 tests: frozen hashes + tamper
  rejection, relocated-root mapping, reference independence,
  12/8/4 recomputation, agreement with frozen extractor, sloped
  off-grid interpolation, full deck variable names/order (tied to
  the frozen deck write line, i(vdd) before v(out)), malformed
  raw rejection, polarity inversion + 019 parity rejection,
  time-gap tolerance, decision edges/just-outside, hot exceedance,
  circuit gate both signs, synthetic unqualified.
- `READINESS.md` — read-only future live-run inspection (ls-only
  PDK/tool provenance, no ngspice run) with exact blockers.
- `evidence_measurement021.log` — test evidence incl. Mission020
  rerun.

## Frozen hashes verified

- `mission020/measurement/extractor020.py` =
  `4b7e2f8d372ed1e2bc1074451931f8e307a7f1402ae05a8d37966c4232f0d828`
- `mission020/measurement/ngspice_reader.py` =
  `9c4ab5f592576cd6180434970bb047cc4cc94a7e2b7b20355552443669862d31`

## Time-gap tolerance justification (ASCII precision)

Deck `.tran` caps output step at 0.5 ns; limit is 0.51 ns
(+0.01 ns, 2%). Raw times reach ~1.46484e-5 s; printed with d
mantissa decimals the quantum is 10^(4−d) ns and a gap (difference
of two rounded endpoints) distorts by at most one quantum:
d=15 → 1e-11 ns, d=8 → 1e-4 ns, d=6 → 0.01 ns (exactly the
allowance). So 0.51 ns covers endpoint rounding for ≥6-decimal
prints (Mission020 generator uses %.15e; %.6e-rounded off-grid
trace tested accepted), while still rejecting systematic 0.52 ns
steps and dropped points (~1.0 ns gaps). A coarser print (%.5e,
quantum 0.1 ns) is intentionally not covered.

## Mission020 rerun + relocated-path mapping note

Rerun in place 2026-12-23: `test_measurement020` 28/28 OK
(see evidence log). Mapping note: Mission020 code resolves sibling
trees via `Path(__file__).parents[2]` — `fourdeck_fake.py` for
`autonomy016/circuit/decks/`, `test_measurement020.py` for
`mission019/extractor/extractor.py`. That is correct only in the
in-place layout. In a relocated/staged copy such as
`mission020_stage/recovery/mission020/measurement/` (which contains
mission020/ but no mission019/ or autonomy016/), parents[2]
silently repoints to the staged root and both paths break.
Mission021 `reference021.recovery_root()` instead ancestor-searches
for a directory actually containing the frozen extractor and the
autonomy016 decks: whole-tree relocation works, a lone relocated
copy fails closed with `recovery_root_not_found` (both tested).

## Live readiness

NOT READY — see READINESS.md. Exact blockers: no owner
authorization for the 4 launches; unchanged decks write raw into
the frozen autonomy016 tree and no isolation option is
approved/proven; ngspice version / transitive PDK deps not captured
under ls-only scope.
