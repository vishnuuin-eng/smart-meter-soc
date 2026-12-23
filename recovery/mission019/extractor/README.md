# Mission019 — raw-waveform D extractor (offline, synthetic-tested)

`extractor.py` replicates the frozen bench D extraction so a future raw
waveform can be re-extracted independently of the stored `pair_avg_uv`.
**0 sims run.** It is tested only on synthetic traces with known answers;
it has never seen a real `.raw` (none are frozen — autonomy016/circuit
holds decks/logs/results only). Do not treat it as validated on silicon
data until `RAW_BASELINE_REQUEST.md` reproductions pass.

## Derivation from the frozen bench

Source: `mission016/chopper/scripts/run016.py::chop_extract` (reused by
autonomy016 via autonomy015 `run015.py`, itself from autonomy014), plus
the autonomy016 decks (e.g. `decks/pair_core125_s105_ff125.spice`).

| Item | Frozen value | Where |
|---|---|---|
| Half-cycle T | 1220.7031 ns | `H_NS`; phi1/phi2 `PULSE(... 1220.7031n)`, Vin PWL toggles every T, chop/chbr every 2T |
| phi1 / phi2 | phi1 0–~536 ns, phi2 delayed 610 ns, width 534 ns | deck `Vphi1/Vphi2` |
| Vin | 2.05 V / 1.25 V alternating each T, 1 ns edges at k·T | deck `Vin` PWL; Vcm = Vdac = 1.65 V |
| Sample | `v(out)` linearly interpolated at `n·T + 1140 ns`, n=0..11 | `chop_extract` `vs` |
| Diffs | `dx = (diff − 0.2·sign(diff))·1e6` µV over `diff(vs)[3:]` (8 diffs, first 3 discarded as settling) | `chop_extract` |
| Pairing | `pair_avg[j] = (dx[2j]+dx[2j+1])/2`, j=0..3; `D = mean(pair_avg)` | `chop_extract` |
| Stored rounding | `pair_avg_uv`, `D_pair_mean_uv` rounded to 0.01 µV in results.json | `chop_extract` |
| Tran | `.tran 0.5n 1.46484e-05 0 0.5n uic` (12T = 14.648 µs) | deck |
| Branch offset | `offset_ns=50` (chbr delayed vs input chop) — affects the waveform, not the extraction arithmetic | results.json, deck PWL |

The 0.2 V step: Vin swings ±0.4 V about Vcm, SC gain −Cs/Cf = −2p/4p =
−0.5, so `v(out)` steps ∓0.2 V per half-cycle; D is the residual after
removing that nominal step, in µV. Sample at 1140 ns sits ~6 ns before
phi2 falls (~1146 ns) and ~81 ns before the next Vin edge — end of the
phi2 transfer phase.

## Extractor contract

`extract_d(times_s, volts)` → `status OK` with `D_uv/pair_avg_uv/dx_uv`,
or `status INVALID` with named errors and `D_uv=None`. Fail-closed on:
non-finite/non-monotonic/duplicate timebase, coverage short of the 12
sample instants (missing cycles), >50 ns interpolation gap at a sample,
rail clipping (0/3.6 V) in the settled window (3T–12T), step magnitude
≠ 0.2±0.05 V (wrong unit/scale), and retained-diff sign pattern ≠
expected polarity. Units are seconds/volts in, µV out; mV or ns inputs
are rejected by the checks, never rescaled. `sample_windows_ns()` exposes
±25 ns windows around each centre for density gating; D itself uses the
frozen point sample, not a window average.

## Ambiguities (explicit, unresolved until raw baseline)

1. **Polarity pattern derived, not raw-verified.** Expected retained
   diff signs (−,+,−,+,−,+,−,+) follow from Vin phase (high on even
   cycles) and SC gain −0.5. No frozen raw exists to confirm the parity
   (reset/initial conditions could shift it). If the baseline
   reproductions show the opposite pattern with |D| matching, flip
   `EXPECTED_SIGNS` — do not fudge D's sign downstream.
2. **Point sample vs window.** Frozen extraction is a single
   interpolated point at 1140 ns, ~6 ns before phi2 falls; ripple/settling
   slope there makes D sensitive to exact sample phase. The extractor
   replicates the point sample faithfully rather than "improving" it.
3. **Rounding.** Producer D came from unrounded pair averages; replay
   recomputes from 0.01 µV-rounded stored values (≤0.005 µV effect).
   Baseline tolerance (±5 µV) absorbs this.
4. **Interpolation.** Producer used `np.interp` on the ngspice timestep
   grid (max step 0.5 ns); extractor uses equivalent linear interpolation.
   A coarser exported trace could shift D — hence the 50 ns gap refusal.
5. **Clipping rails** assume ff supply 3.6 V (both baseline corners are
   ff); a tt/ss trace (3.3/3.0 V) would need `RAILS_V` revisited.

## Tests

`PYTHONPATH=mission019/extractor python3 -m unittest test_extractor -v`
— 7/7: known-answer hot (−572.5 µV) and cold (+38.125 µV) traces,
clipped, missing cycles (truncated/late-start), invalid timebase
(duplicate/reversed/gap/ns-as-seconds), swapped polarity, mV-as-V unit.
