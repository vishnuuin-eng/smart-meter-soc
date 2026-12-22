# Offline16 — UG0-stop accepted; four separate authorization requests (2026-12-22)

**Owner decision recorded:** UG0-stop only. All failure evidence and commit
history preserved. Phase B147 HOLD. No execution in this pack: 0 simulator,
MC, build, layout, send. No acceptance criterion weakened. Root-cause
diagnosis prioritized over parameter sweeps. Approving any one request
approves no other; silence = HOLD, 0 spend.

State retained: F6 FAIL; T19/U18/UG19 infrastructure stops (timestep-too-small
at pb_fold, no circuit verdict); fnoicor=1 ~78.7 dB FAIL; 20 mV FAIL;
tt offset sigma 0.720 > 0.70 mV FAIL; REG C05 MC FAIL; adoption/architecture/
freeze HOLD; F5 preferred research, candB fallback. PPA unchanged: die
3.3x3.3 mm, logic 1.037 mm2, SRAM 3.109 mm2, AFE 4.77 mW tt, FW 14,718 B,
reserve 1,666 B. CPA headline UNKNOWN (no valid design denominator).
Heads at preparation: smart-meter e262f8e, AEIC f2785762.

Each request below is a standalone file with objective, exact budget,
dependencies, acceptance, stop rules, electrical/PPA/CPA impact, and exact
approval wording: AUTH_OP1.md, AUTH_SCREEN14.md, AUTH_CHV26.md,
AUTH_HOSTBUILD.md. Machine form: requests.json. Consistency test:
test_auth.py.

## Priority order (root-cause first)
1. OP-1 cap1 — root-cause input for flicker model question; cheapest.
2. CHV26 — startup root-cause diagnosis (testbench asymmetry first).
3. host-build cap1 — firmware footprint root fact for freeze blockers.
4. screen14 — realizability screen of fragile hypothesis; entry criteria
   currently unmet under recommended M-B, so last / hold unless directed.

## Consolidated if all four approved separately
41 decks (1+14+26) + 1 host build, MC 0. Counting: every invocation counts,
pre-incremented, failures included; contingency infrastructure-only, never
result retry; unspent expires, no carry-over; stop on first gate failure;
no retrospective threshold edits; tolerance declared per deck, cross-tolerance
comparison = ABSTAIN.
