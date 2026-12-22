# Autonomous convergence/settling (workstream A) — root cause found, trustworthy extraction demonstrated

Spent **24/24** ngspice invocations (ledger pre-incremented, failures
preserved, no identical retry), ngspice-42, F5_hot ff/125 C/Vdd 3.6,
Vinj -0.5 mV unless stated. Pre-registered in `DESIGN.md` (+4 amendments
recorded before each spend stage). **No spec/limit relaxation**
(500/500/50 unchanged), no Phase B147 licence, adoption/architecture/
freeze HOLD, F5 preferred research / candB fallback, fnoicor=1 / 20 mV /
tt sigma FAIL retained, PPA unchanged (die 3.3x3.3, logic 1.037,
SRAM 3.109 mm2, AFE 4.77 mW, FW 14,718 B, CPA unknown). No push by author.

## Root cause [M]

The T19/U18/UG19 `timestep too small ... pb_fold` abort is a Newton
divergence at the breakpoint where the **Vin 1 ns step coincides with
the phi1 rising edge**, requiring jointly the ultra bundle
(reltol 3e-6 + abstol 3e-13 + maxstep 0.05n). It is not a circuit
settling failure and pb_fold is a symptom node, not the cause:

- New measurement family: state-initialised single/multi-cycle restart
  (SCR) from the archived periodic state + 524 ns phi2 preamble.
  1 cycle exact-edge passes; **x8 exact reproduces the abort at its
  8th phi1 edge** (23.602 us, timestep 2.76e-23, node vdd#branch;
  garbage out_absmax 10.53 V in raw). All 7 aborts in this campaign
  land exactly on a phi1 edge (verify 19/19 PASS).
- Removing coincidence rescues at full TOL2, DUT unchanged:
  **bx8_stagger** (Vin steps 200 ns before phi1, during phi2) rc=0,
  **bx8_ramp50** (Vin ramped 50 ns) rc=0.
- Not rescues: stiff ideal pb_fold source (aborts, node moves to
  xota.nd1), switch vh 0.2, clock edges 20 ns, gmin=1e-10,
  gshunt=1e-11 (all abort at a phi1 edge). 10p pb_fold decoupling
  passes but is diagnostic only — with stiff-pb_fold failing, the cap
  pass is a timestep-path perturbation, not root-cause proof and not
  an adopted design change.
- Tolerance factorial (attribution only, **no fence adoption**):
  loosening any one of reltol->1e-5, abstol->1e-12, maxstep->0.1n
  passes; vntol->1e-7 does not (identical abort). So reltol/abstol/
  maxstep are each jointly necessary in the bundle; vntol is not.
- OTA/bias core alone is clean: follower step 1.45->1.85 V/10 ns,
  Cl 5p, TOL2 rc=0, err_long +0.88 uV, tail ~0.

## Trustworthy settling/offset extraction [M]

SCR + stagger (or ramp50) + **one conditioning cycle** (first
transition is IC-contaminated: e_long -979.2 vs archived tight j6
-994.9 uV, 15.7 uV, nb_cascn preamble drift +1.04 mV — do not extract
cycle 0):

- Cycle-1 e_long: exact -213.742, stagger -213.826, ramp50 -213.78 uV
  vs archived cap8 tight j7 -213.869 uV (diff <=0.13 uV; criterion
  10 uV). Stagger-vs-exact diff 0.083 uV: stimulus timing change does
  not move the measurement.
- Cross-tolerance spread (stagger): TOL2/TOL1/gear-TOL2 e_long spread
  **0.014 uV**; default tolerance reproduces the known +125.18 uV
  numerical shift (default tolerance remains untrustworthy — fence
  stands, now with a converging ultra check).
- Cycle-1 tail -7.90 uV (<=50), D 13.08 uV (<=500). 8-cycle stagger
  e_long sequence drifts smoothly (-213.83 -> -229.17 odd,
  -979.21 -> -1007.54 even), no discontinuity.
- Offset slope single-transition: K = 973.9 uV/mV (cycle-1 parity;
  archived row mean 986.3), midpoint residual -0.050 uV across
  Vinj -0.5/0/+0.5 mV — extraction is linear and self-consistent.
- Cost: x4 stagger TOL2 26.4 s vs 12-cycle ultra 56.6 s aborting;
  x8 stagger 50.6 s completing at TOL2 (old family never completed
  at TOL2). Conditioning cycle is the price of IC fidelity.

## Recommended measurement contract (for parent/owner adoption decision)

1. Stimulus: Vin/DAC step completes >=200 ns before phi1 rise
   (stagger) or ramp >=50 ns — physically input settling during phi2;
   coincident 1 ns step + phi1 edge is a testbench artefact, ban it.
2. State-initialised restart + >=1 conditioning cycle, extract from
   cycle >=1; or full-length stagger deck if cycle count matters.
3. Tolerance fence: TOL1 minimum, TOL2 ultra check now converges
   under stagger and agrees within 0.014 uV; default tolerance banned
   for extraction (125 uV shift).
This re-opens a *different* extraction path; it does not by itself
re-qualify the old 12-cycle contract, license Phase B147, or change
any retained FAIL. Next routine step (new budget): apply SCR+stagger
to C05 tt/cold gated rows + candB/F5 controls and re-derive K/Q with
the same gates; validate stagger offset (200 ns) sensitivity and a
second corner before any Phase B proposal.

## Files

`DESIGN.md` pre-registration, `scripts/run_conv.py` (deck builder +
ledger), `scripts/verify.py` (19/19 PASS, 0 ngspice),
`tests/test_conv.py` (ALL_PASS), `ledger.json` 24/24, `results.json`,
`transitions.json`, `reference.json`, `verification.json`,
`decks/*.spice` + logs (raws 3.6 GB local under `MANIFEST.sha256`,
exclude from push/ZIP).
