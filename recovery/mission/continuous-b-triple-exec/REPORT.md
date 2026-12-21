# B triple-gate campaign cap177 — Phase 1 FAIL, Phase 2 BLOCKED (not executed)

Owner approval 2026-12-22 00:42 IST: "B triple-gate cap177".
Proposal `../continuous-b-redesign/REPORT.md` §2/§5/§6. Limits
500/500/0.70 unchanged, dual reporting legacy. **Adoption HOLD,
F5 preferred research, candB fallback. Retained FAILs unchanged:
fnoicor=1, 20 mV, tt σ 0.720>0.70.** No push/ZIP/state-file edits
(parent). Subjects/bias verbatim from
`continuous-b-a2-exec/scripts/ba2.py` (F5 / candB / C05 REG
src_scale0.5); harness2 primitives reused.

## Verdicts

- **Phase 1 (cap30): FAIL** — stop rule fired: amplitude-solved vs
  K0-subtracted Q discrepancy >50 µV on 6/9 subject/corners
  (primary definition, below). Extraction not validated; Phase 2
  not authorised on this ground alone.
- **Phase 2 (cap147): BLOCKED, 0 spent** — two independent blocks:
  (1) Phase 1 FAIL; (2) **no explicit owner cold-spec pick (§5)
  recorded**: approval message was cap177 only, and records
  searched (`APPROVAL_LEDGER.json`, `CURRENT_STATE.json`,
  `NEXT_ACTION.md`, `TASK_QUEUE.json`, `CONTINUOUS_*.md`) still list
  cold offset/cal pick as pending. No pick invented, per proposal
  condition. Decision needed (exact): cold purpose energy vs DC
  (§5.2) + σ_cold≤0.93 mV adoption (§5.1) + cal FW option
  (i)/(ii)+(iii)/(v) if any — and, after this Phase 1 result, an
  extraction-method decision before any Phase 2 spend.

## Ledger

28/177 total; Phase 1 28/30 (18 amplitude SC + 9 follower/AC +
1 contingency: pre-campaign `ngspice --version` probe counted
fail-closed, no circuit evaluated); Phase 2 0/147. Contingency
1/3; remaining 2 unspent (no infra/extraction failure occurred —
discrepancy is a result, not a failure to retry). Every invocation
pre-incremented in `ledger.json`; all 27 decks rc=0, raw/logs
retained local (`decks/` 54 files incl. AC raw, `logs/` 27).

## Method (pre-registered in `scripts/triple.py` docstring)

Long-settle SC: phi2 2,600 ns, period 3,286 ns, rst 200 µs,
t_sample=phi2+530 ns, t_mid=+1,500 ns, t_long=+2,500 ns, linear
interp, steps dx[3:] (8), parity s_j=+1 even/−1 odd, K0=666.7 µV/mV.
Amplitudes: 1× vin 1.25↔2.05 V (output step 0.2 V), 0.5× vin
1.45↔1.85 V (step 0.1 V); e_j(amp)=(|dx_j|−0.2·amp) µV at t_long.
Amplitude solve e=q_j·amp+s_j·K·Vos ⇒ q_j=2(e1−e05), Q_amp=max|q_j|.
K0 method qK_j=e1_j−s_j·K0·Vos, Q_K0=max|qK_j|; primary Vos =
follower-deck Vos, dual Vos = SC-deck op offset (b_controls
precedent). D=max_j|e_sample−e_long| at 1×. Tail fence
max|e_long−e_mid|≤50 µV per deck. Follower+AC deck: follower op
(Vos) + L-servo AC gain (harness2 precedent, gain at 10 kHz
primary) in one invocation, two OTA instances sharing bias.
Corners tt (typical, 3.3 V), cold (ss, 3.0 V, −40 °C), hot
(ff, 3.6 V, 125 °C). Independent recompute `scripts/verify.py`
(separate parser, raw/logs only) → `verification.json`:
**verdict match, 0 mismatches**.

## Results (µV unless noted; legacy = 1× sample dxmax, dual-reported)

| row | legacy | long | Q_amp | Q_K0 (fol Vos) | Q_K0 (SC Vos, dual) | disc primary | D | tail max | Vos fol mV | A 10k dB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| F5 tt | 23.2 | 27.9 | 65.1 | 28.4 | 28.7 | 36.7 | 9.0 | 5.0 | −0.001 | 69.5 |
| F5 cold | 24.1 | 26.9 | 14.8 | 31.2 | 33.3 | 16.4 | 10.8 | 5.0 | −0.006 | 72.5 |
| F5 hot | 696.4 | 677.8 | 349.0 | 676.5 | 675.9 | **327.5** | 18.7 | 4.9 | +0.002 | 69.0 |
| candB tt | 108.7 | 116.8 | 20.1 | 118.2 | 119.0 | **98.1** | 8.1 | 5.0 | −0.002 | 69.1 |
| candB cold | 276.9 | 279.2 | 15.3 | 78.2 | 36.8 | **62.8** | 12.2 | 5.0 | −0.301 | 74.4 |
| candB hot | 2,436.1 | 2,368.9 | 1,875.0 | 2,184.1 | 2,092.0 | **309.2** | 67.2 | 4.9 | +0.277 | 54.1 |
| C05 tt | 24.1 | 27.6 | 65.2 | 28.1 | 28.4 | 37.1 | 9.8 | 5.0 | −0.001 | 69.5 |
| C05 cold | 416.9 | 422.0 | 15.0 | 127.4 | 34.3 | **112.4** | 9.6 | 5.0 | −0.442 | 72.6 |
| C05 hot | 26.2 | 27.0 | 84.2 | 26.0 | 25.5 | **58.2** | 12.3 | 5.0 | +0.002 | 68.9 |

Stop-rule evaluation: discrepancy >50 µV on F5_hot, candB_tt,
candB_cold, candB_hot, C05_cold, C05_hot ⇒ **stop**. Other stops
did not fire: candB-hot G1 FAIL both methods (1,875 / 2,184 >500);
cold controls G1/G2 PASS both methods (F5 cold 14.8/31.2, D 10.8;
candB cold 15.3/78.2, D 12.2); tail fence ≤5.0 µV all 18 SC decks.
K fence: A(10 kHz) 54.1–74.4 dB, no row <40 dB (1 kHz gain
~31.7 dB all rows is the L-servo/Cac artifact, not used; precedent
gain point is 10 kHz). Legacy reproduction vs prior controls
exact: F5 cold/hot 24.1/696.4, candB cold/hot 276.9/2,436.1 µV.

## Interpretation (measured; mechanism labels [E])

1. **Amplitude-linearity assumption fails.** q_j is not
   proportional to step amplitude: at tt/hot, Q_amp (65–349 µV)
   differs from Q_K0 by up to 327 µV, and F5-hot Q_amp=349 would
   pass G1 while Q_K0=676 fails — smaller steps stay in a
   higher-gain output region, so linear extrapolation from
   0.5×/1× underestimates the 1× quasi-static error where gain
   collapse is level-dependent [E]. Amplitude-solved q therefore
   cannot validate/replace K0 subtraction as proposed.
2. **Vos definition matters and was conflated.** Follower Vos /
   SC-op offset ratio = 0.667 where |Vos| is large (candB cold
   −0.301/−0.452 mV, C05 cold −0.442/−0.662, candB hot
   +0.277/+0.415): SC op offset ≈1.5× follower Vos, so K0=666.7
   µV/mV is calibrated to the SC-op definition, not follower Vos
   (implied K vs follower Vos ≈875–921 µV/mV cold). Primary gate
   used follower Vos as pre-registered; dual column shows the
   precedent definition. **FAIL is robust either way**: dual
   discrepancy still >50 µV on F5_hot (326.8), candB_tt (98.8),
   candB_hot (217.1), C05_hot (58.7). No post-hoc gate change made.
3. What survives: D ≤67.2 µV everywhere (dynamic settling is not
   the binding mechanism), tail fence clean, cold Q small under
   every method (≤127 µV), C05 hot legacy 26.2 µV / Q_K0 26.0 µV
   (REG bias holds hot where F5/candB collapse), C05 cold legacy
   416.9 µV offset-dominated (Vos −0.442 mV follower).

## Next (owner/parent)

Extraction redesign decision required before any Phase 2: e.g.
fix Vos definition in contract (SC-op vs follower, K rescaled
accordingly) and validate K0 subtraction directly, or a different
amplitude protocol (more amplitudes / level-resolved q) under a
new bounded approval — Phase 1 contingency/unspent Phase 2 cap
does not authorise it. Cold-spec pick (§5) still required
independently. Adoption HOLD; no circuit change; PPA unchanged
(no design change in this campaign).

Files: `REPORT.md`, `results.json`, `ledger.json`,
`verification.json`, `scripts/triple.py`, `scripts/verify.py`,
`decks/` (27 .spice + 27 .raw), `logs/` (27), `MANIFEST.sha256`.
