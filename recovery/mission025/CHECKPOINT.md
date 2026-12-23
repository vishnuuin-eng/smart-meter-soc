# Mission 025 — GF180 chopper trim testable + layout cost (offline)
Verdict: CONDITIONAL_PASS (offline). NOT SYSTEM_READY. Production HOLD. 0 simulations. Baselines/12-launch/adoption HOLD. Blockers 12 open/0 retired. Capability 3 VERIFIED/9 PARTIAL. Baseline smart d9cf46c390a2029837b35abb8b8bf2309bdbdc9d, AEIC 69f75e16943579ad8d351835715b42a4367052b9 (sync records; remote re-verified at push).
## Lead circuit decision
Candidate A corrected and inspectable: PFET unit sources from VDD steered to dummy/L/R NMOS diode buses, NMOS mirror outputs (m1 l6u vs input m16 l6u = exactly 1/16) sink nd1c/nd2c, 16nA/unit nominal, LSB_D 16.0-26.7uV over gm 1.0-0.6mS (20uV at 0.8mS), range +-496..827uV. Mission024 polarity (NMOS sinks into NMOS diodes, no source) and silent 1/32 ratio (8nA) retired. Static checker ALL PASS. Power code-independent 7.936uA/OTA incl dummy =28.57uW/OTA; x3+ref 100.5uW, x6+ref 186.2uW. Gate area 324.9um2/OTA+93.4 shared.
Code-map reconciliation: analysis 25uV-step LOO screens 338.95/352.02 worst331.82; frozen circuit nominal 20uV step (codes -3..+18 for same clip range, LOO codes 9,0,7,0,13,9,4,5,12,8,0) arithmetic screens 333.00/341.70 worst330.96. Calibration measures actual slope/sign, so gm error absorbed in code choice within range; sensitivity sweeps in analysis/.
## Analysis
Global shift infeasible gap196.72 best598.36 FAIL; per-die LOO passes arithmetic; temp-comp separate. Negative controls all FAIL. Held-out cold invariance verified. Hot 714.79/572.86 FAIL, cold481.93/330.96 thin pass retained.
## Candidate B
Mission024 B3 retired: sign error (desired dD/dnb=-5uV/mV, predicted +5..+10), CTAT weaker-hot sink raises nb, guard diode is upper clamp only. Corrected B' PTAT stronger-hot sink gated on nb-forcing slope <=-3.2uV/mV; A independent of B. Cnb 10pF deck vs 2pF ledger unresolved.
## Layout (same variant, no fit claim)
Given totals reconciled; x6 printed 432867 underbooks 30um2 (correct 432897). Candidate A rebuilt x3 5602um2 nominal (not 1650 booked), B x3 2063. Corrected A+B x3 total 436631 usable margin -15881 reserve -28256 FAIL; evidence-matched +core125x3 -28739/-41114. Geometry v2 stack275 exact 0 overlap but congestion -15910 FAIL, zero recovered.
## Experiment / next decision
Gate0 zero-sim isolation proof owner decision -> Gate1 4 baselines -> Gate2 4 nominal code0/+14, cap8, first invalidity stops, no retries. Interaction ~0 desired for fixed trim (supersedes 024 H_TRACK). Smallest decision: approve Gate0 only or keep HOLD.
Retained: hot MC, flicker, 20mV, AFE fit, foundry DRC TOOL_BLOCKED, POR/security.
