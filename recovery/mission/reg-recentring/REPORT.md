# REG recentring campaign — STOPPED at Gate G1 (measurement chain)

**Verdict: BLOCKED. Stop rules 2 + 5 triggered in Phase 1; campaign
stopped, no Phase 2/3/4 spend, no W\* selected, nothing adopted,
nothing pushed (parent pushes). F5 = preferred research candidate,
candB = fallback, production HOLD — unchanged. fnoicor=1 (≈78.8 dB)
and 20 mV (≈67.9 dB) FAIL retained for every variant (not re-measured
here; Phase 2 not reached). AZ60/blind18 not approved, not touched.**

**Budget: 34 / 248 ngspice invocations** (`ledger.json`, every
invocation named incl. failures: 1 preflight `--version` counted
conservatively + 32 Phase-1 grid decks + 1 contingency diagnostic
replacement). Contingency used 1 of ≤6 (Phases 1–3 pool); MC pool
untouched. Wall clock ≈10 min of 4 h. Unspent 214 expire unless the
owner approves a continuation (options below).

## What happened — two distinct defects, neither is REG sizing

### 1. Executor template error in combined SC decks (proven, fixed, not re-run)
Phase 1 SC decks were `.op`+`.tran` combined per proposal. To make
the OP a follower, the executor changed the reset pulse from P1's
`PULSE(0 3.3 0 2n 2n 40n …)` to start-high/release-500 ns. That moved
the Int1 output common-mode from P1's ≈1.39 V to ≈1.76 V and changed
every SC dx error: W120 ss+V3.0 measured **497.0 µV** vs the P1 probe
**412.4 µV** under identical sizing — an 85 µV contradiction,
triggering stop rule 5 (measurement chain first) and the Phase-0
pre-registered >20 µV alert. tt/ss/ff/ff+V3.6 dx also shifted
(e.g. tt 6.4 vs P1 W60 10.4 µV) though all remained ≪500 µV.
AC decks are unaffected (extra OP prints only; PM/gain/GBW valid).
Subcircuits are byte-identical to P1 except the `m` multiplier
(Phase-0 hash check: 172/172 P1 manifest entries verified, bias/OTA
subckt text found verbatim in P1 deck).

**Contingency diagnostic (1 deck, `p1grid_W120_sc_ss_V3.0_r1`):**
same combined deck with P1-exact rst pulse reproduces the probe
**exactly: dx = 412.388 µV**, output sequence identical to P1.
OP-before-tran does not perturb the tran. Corrected template is
therefore known and trivial; re-running the 20-deck SC grid under it
would exceed the contingency allocation (≤6) and, with all later
phases, the 248 cap (34 + 20 + 64 + 14 + 120 = 252) — so it was not
improvised.

### 2. G1 sat-margin row definition fails every W at ss+V3.0 OP
OP extraction (follower, out≈1.65 V) at ss+V3.0 gives worst OTA sat
margin **−253/−248/−243/−239 mV** for W90/100/110/120 (device
`xmnc1`; na collapses to 0.747 V, na−nd1 = 34 mV at W120, because
the PMOS mirror stack runs out of headroom at ss + 3.0 V with output
held at 1.65 V, above vcm = VDD/2 = 1.5 V). This is independent of
nb recentring and of the rst defect (diagnostic deck: same −239 mV),
and the same OTA mirror stack is in F5/candB. At nominal tt/ss/ff OP
the margin is positive (ss: +36/+43/+49/+55 mV by W). As written
("sat margin >0 in every OP extraction", SC rows include ss+V3.0),
G1 is unpassable in W90–120; whether the intended scope was nominal
OP rows only is an owner clarification, not an executor threshold
change (stop rule 7).

## Phase 1 grid as measured (SC rows flawed-harness, AC/OP valid)

| W (m) | nb tt/ss/ff V | na−nd1 ss mV | SC µV tt/ss/ff | SC ss+V3.0 / ff+V3.6 µV | PM° tt/ss/ff | sat ss / ss+V3.0 mV |
|---|---|---|---|---|---|---|
| 90 (9) | 1.601/1.830/1.372 | 162 | 6.4/9.2/5.2 | 532.6 / 4.2 | 30.73/31.09/28.59 | +36 / −253 |
| 100 (10) | 1.594/1.823/1.365 | 169 | 6.4/8.9/5.2 | 519.2 / 4.2 | 30.72/30.98/28.58 | +43 / −248 |
| 110 (11) | 1.588/1.817/1.359 | 175 | 6.4/8.8/5.2 | 507.5 / 4.2 | 30.72/30.89/28.57 | +49 / −243 |
| 120 (12) | 1.583/1.811/1.354 | 181 | 6.4/8.7/5.2 | 497.0 / 4.2 | 30.71/30.83/28.57 | +55 / −239 |

Gain/GBW tt 69.47 dB / 24.94 MHz all W; power tt 0.5148 mW all W.
Corrected-template evidence: W120 ss+V3.0 SC **412.4 µV PASS**
(≤450 margin target), nb ss 1.811 V, na−nd1 ss 181 mV — matching the
P1 probe. Binding-row trend is monotonic in W in both harnesses;
W120 is the binding-margin maximum by trend, but **no W\* is
selected** because G1 as written was not met and the grid SC rows
are not identical-condition evidence. W60 ss+V3.0 503.6 µV FAIL and
all P1 FAILs retained. No MC statistics (Phase 4 not reached; REG
mismatch σ still unmeasured). No F5/candB control rows run
(Phase 3 not reached); P1 control numbers stand.

## Owner disposition options (each needs explicit approval)

1. **Recommended — continuation within remaining 214:** clarify G1
   sat-margin scope (nominal OP rows), accept W120 selection on
   corrected binding evidence + monotonic trend + valid AC/nominal
   OP, re-run W120 Phase-1 SC tt/ss/ff/ff+V3.6 corrected (4 decks),
   then Phase 2 (64) + Phase 3 (14) + Phase 4 MC (120) with
   corrected template throughout. Total ≈34+4+198 = **236/248**.
2. **Fresh corrected campaign:** re-run full grid + all phases under
   corrected template and clarified G1; needs cap amendment
   (≈252 total incl. this spend, or a new 248).
3. **Stop REG recentring:** retain W60 FAIL, F5 preferred with
   resistor-tolerance risk explicitly accepted, or candB fallback —
   per proposal failure disposition. Adoption remains HOLD either way.

## Files
`REPORT.md`, `results.json` (Phase 0 freeze, grid, G1, diagnostic),
`ledger.json` (34/248), `scripts/reg.py`, `decks/`, `logs/`,
`ota_fc_candb_exp.spice`, `bias_gen_candb_exp.spice`,
`afe3_candb_gen.spice` (generated Phase-0, unused), `MANIFEST.sha256`.
Raw waveforms deleted after metric extraction (regenerable from
decks+script; script SC template corrected to P1-exact rst after the stop,
matching the diagnostic deck; flawed decks retained in `decks/` as-run).
No selected-W bias file (no W\* selected). No signoff/freeze/
tapeout/compliance claim.
