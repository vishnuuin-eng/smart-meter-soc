# Mission022 workstream B — measurement contract

Zero simulations. Synthetic fixtures only. Frozen Mission016–021
files untouched (read-only imports/hashing, `python3 -B`).
Writes only in `mission022/measurement/` (docs in
`mission022/docs/`). No push, no ZIP from this workstream.

## What this closes vs Mission021

1. **Full 23-column format** (`format022.py`): the frozen decks
   write 22 variables; ngspice prepends `time`, so a genuine deck
   raw has exactly 23 variables/columns per point (24 tokens with
   the point index). Mission020/021 fixtures mostly used a
   3-column subset and the frozen reader/extractor accept any
   identity-selected superset/permutation — correct for
   measurement, but *measurable ≠ deck-format*. `format022`
   fail-closed requires exact count/names/order/types/indices,
   `No. Variables: 23`, and token count `No. Points × 24`, layered
   on top of (not replacing) the frozen reader. Tests tie the
   22-variable order to all four frozen deck `write` lines, use a
   distinct sentinel per (column, point) to catch column shifts,
   and reject 22/24-column, subset, swapped `i(vdd)`/`v(out)`,
   renamed, wrong-type, token-dropped/extra and non-finite-column
   raws. The swapped/subset cases still measure OK through the
   frozen extractor — that distinction is asserted explicitly.
2. **Decision contract: single rule, stored target**
   (`decision022.py`): reproduction is inclusive ±5 µV vs the
   stored producer-rounded target column
   (−572.86 / −548.01 / +38.09 / +86.84 µV) and nothing else.
   `pair_mean_uv` (−572.86 / −548.0125 / +38.09 / +86.835 µV) is
   informational only and carries **no verdict field** — the
   second verdict is what allowed Mission021's README/draft to
   state the pair mean as the acceptance basis while
   decision021/checkpoint/verdicts used the stored target (see
   `../docs/READINESS.md` supersession). Hot reproduction still
   requires |D| > 500 µV; circuit gate |D| ≤ 500 µV separate;
   `qualified` always False; polarity/parity rules unchanged.
3. **Discriminating edges**: on `pair_core125_s109_ffm40`
   (stored 86.84, pair mean 86.835):
   D=81.838 µV → **FAIL** (5.002 from stored; 4.997 from pair
   mean would pass) and D=91.838 µV → **PASS** (4.998 from stored;
   5.003 from pair mean would fail). Hot seed-109 pair
   −553.011 FAIL / −543.011 PASS likewise. Inclusive stored
   edges (81.84/91.84) pass, just-outside fails, all four decks.
4. **Intermediates 12/8/4/D**: hand-computed distinct residuals
   dx=[80,−20,60,10,−40,90,30,−50] µV → 12 absolute samples,
   4 distinct pair averages [30,35,25,−10] µV, D=20 µV, asserted
   stage-by-stage for the independent reference and for
   reference-vs-frozen-extractor agreement
   (`format022.intermediates_agree`). A permuted-residual trace
   with the same D fails the stage check — D-only comparison is
   explicitly insufficient.

## Non-GF180 fixture reuse note

Every trace/raw in this suite (and the Mission020/021 suites it
reuses patterns from) is a hand-built synthetic plateau fixture:
ideal ±0.2 V steps plus chosen µV residuals and invented sentinel
columns. No GF180 device, PDK model, deck netlist or ngspice run
is involved. Reusing the fixture across missions therefore adds
parser/extractor/decision-arithmetic coverage only; the counts
are **not** independent circuit qualifications, say nothing about
settling, noise, mismatch or phase in real GF180 waveforms, and
retire no blocker. Synthetic results are `qualified=False`,
`live_authority=False`, `sims_spent=0` by construction. Only a
future owner-approved live raw, passing the full-23 format gate
plus frozen extractor plus single-rule decision, would test the
real waveform path — and even then reproduction ≠ qualification
(four seen seeds).

## Files / evidence

- `decision022.py`, `format022.py`, `test_measurement022.py`
  (15 tests), `evidence_measurement022.log`.
- Run: `PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest
  discover -s mission022/measurement -p 'test_*.py' -v`
  from `recovery/`.
- Frozen extractor/reader hashes re-verified in-suite via
  Mission021 `reference021.verify_frozen()`
  (extractor020 `4b7e2f8d…d828`, reader `9c4ab5f5…2d31`).
