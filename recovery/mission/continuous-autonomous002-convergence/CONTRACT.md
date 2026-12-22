# Corrected SCR-stagger extraction contract (C34, workstream B convergence)

Status: measurement contract only. **Not electrical qualification.**
No Phase B147 licence, no adoption/architecture/freeze, no spec/limit
relaxation: **Q/D/tail limits 500/500/50 uV unchanged**. F5 preferred
research / candB fallback; fnoicor=1, 20 mV, tt-sigma FAILs retained.
No retired 12-cycle deck revival: only the SCR stagger family
(state-initialised restart + Vin stagger) is used for new decks.
Archived 12-cycle results are comparison references only.

## Audit finding that motivates this contract

Prior campaign (`continuous-autonomous-convergence`) headline
cross-tolerance spread **0.0138926 uV was cycle 0** — the conditioning
transition its own report says is IC-contaminated ("do not extract
cycle 0": e_long -979.2 vs archived tight -994.9 uV). Its verify.py
computed the spread from `results.json` first-transition values while
per-transition extraction (transitions.json) was available. The
identical-transition cycle-1 spread is **0.0902649 uV**. Both are
reproduced from raw waveforms in `audit.json` (0 new ngspice).
Conclusion unchanged in kind (TOL1/TOL2/gear agree << 10 uV) but the
citable number is the cycle>=1 one; cycle-0 spread is void as evidence.

## Frozen extraction rules

1. **Conditioning exclusion**: cycle 0 is never extracted, gated, or
   quoted as evidence. Extraction cycles are identical across every
   deck in a comparison set (here cycles 1..6 of x7 decks); any
   cross-deck spread/diff asserts the same cycle index, same Vinj,
   same row, same stagger unless that variable is the one under test.
2. **Parity/direction**: even cycle = Vin lo->hi, out rising, sign
   s=+1; odd cycle = Vin hi->lo, out falling, s=-1. Rising and falling
   transitions are reported separately (K_rising, K_falling, per-parity
   e/drift/default-shift). Pooling parities into one number without
   the parity split is prohibited (default-tolerance shift and K are
   parity-dependent: prior F5_hot default shift +125.18 uV even vs
   +0.41 uV odd at cycle 1).
3. **e definition** (unchanged): pre = v(out) at phi1_start-10 ns;
   e_tag = (|v(out) at phi2_start+{530,1500,2500} ns - pre| - 0.2 V)
   in uV; tail = e_long-e_mid; D = |e_sample-e_long|. phi1_start =
   600+3286*c ns, phi2_start = phi1_start+610 ns, period 3286 ns,
   phi1 width 534 ns, phi2 width 2600 ns, clock edges 2 ns,
   switch sw(vt=0.5 vh=0.05 ron=20 roff=1e10), Cs=Cd=2p Cf=4p Cl=1p.
4. **Stagger definition (completion-based)**: Vin ramp (1 ns) must
   *complete* before phi1 rise starts. Nominal "200 ns stagger" =
   Vin step starts 200 ns before phi1_start, completes 199 ns before
   phi1_start (201 ns before phi1 reaches 3.3 V). Contract minimum:
   completion >=100 ns before phi1_start, to be sensitivity-checked
   at 99/199/399 ns completion lead (stagger100/200/400 start-lead).
   Coincident Vin+phi1 step (completion after phi1_start) is banned.
5. **Tolerance fence**: TOL1 minimum for any extracted value
   (reltol=1e-5 abstol=1e-12 vntol=1e-7, maxstep 0.1n, one bundle,
   no mixing within a K/Q row). TOL2 (3e-6/3e-13/3e-8, maxstep 0.05n)
   is a crosscheck on identical transitions, not a substitute:
   |e_TOL2-e_TOL1| per extracted cycle reported; >10 uV on any cycle
   = numerical non-convergence, stop and redesign, do not silently
   adopt TOL2. Gear+TOL2 optional second crosscheck.
6. **Default-tolerance negative controls**: default bundle (no
   .options, maxstep 0.5n, as prior campaign) decks are negative
   controls only, never extracted for K/Q. Per-parity default-minus-
   TOL1 shift reported; a large shift on a parity confirms the fence
   is load-bearing there, a small shift does not license default.
7. **Drift**: same-parity e_long sequence over extracted cycles
   reported per parity (step-to-step and total). Drift is data, not
   averaged away; Q uses max over all extracted cycles (worst cycle),
   so drift cannot hide in a mean. Residual IC contamination would
   show as anomalous first-extracted-cycle deviation vs the
   same-parity drift trend; flagged if |e(c1)-e(c3)| differs from
   |e(c3)-e(c5)| (odd) or even analogue by >10 uV.
8. **K/Q re-derivation**: d=0.5 mV; K_c = s_c*(e_c(+d)-e_c(-d))/(2d)
   uV/mV per extracted cycle; K_row = mean, K_rising/K_falling =
   parity means, within-parity range % reported. Midpoint residual
   m_c = (e_c(+d)+e_c(-d))/2 - e_c(0). Q = max_c |e_c(0) - s_c*K_row*
   Vos_fol| over extracted cycles (Q6 here; archived Q was over 8
   steps of the 12-cycle deck — labelled, not identical). Vos_fol is
   the archived follower offset per row (bv2 phaseA_reused); Q also
   dual-reported with parity-K and archived K where available.
   D = max_c D_c, tail = max_c |tail_c|. Limits Q<=500, D<=500,
   tail<=50 uV unchanged.
9. **Mismatch classification**: a row's archived-vs-new difference is
   *numerical* if TOL1/TOL2 identical-transition agreement is tight
   (<=10 uV) while archived (default-tol 12-cycle) differs materially;
   *physical* if the converged (TOL1, TOL2-checked) Q/D/tail itself
   violates 500/500/50; *both* if both hold. Classification is about
   the extraction/circuit evidence, not a qualification verdict.
10. **Provenance**: deck sha256, IC source (archived raw/log + sample
    time), subckt source, ngspice binary path, ledger pre-incremented,
    every invocation counts incl. failures, no identical retry,
    unspent expires. Raw column asserted `v(out)` by name.
