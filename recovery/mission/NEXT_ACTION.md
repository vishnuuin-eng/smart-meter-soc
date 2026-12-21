# Next action (2026-12-21)

## Immediate (authorized, bounded)
1. Candidate C FF settling iteration — max 200 solver evaluations or
   2 hours; success = ff SC dx err ≤500 µV with fnoicor=0 SNDR/PM/power/
   area not regressed vs candB; fnoicor=1 and 20 mV FAILs dual-reported.
   Adoption remains owner decision even if fixed.
2. Prep-only (no signing/live/install): sampling-switch/level-shifter
   design plan (D-27), supply-noise PSRR plan (D-31), comparator-noise
   re-measure plan, OTA layout/PEX plan, A0 readiness re-verification.

## Waiting on owner (do not start on acknowledgement)
- Adopt C (post-fix) vs candB; flicker-corner policy / foundry-silicon
  correlation route (D-30).
- Sign/defer/reject RTL freeze form → A0 only, 240 min cap (D-32/D-02).
- KLayout 0.30.9 privileged install (D-05).
- Spec disposition: 201 mV provisional amplitude, 20 mV FAIL, any
  chopping/auto-zero architecture study implementation.
- P1 licensed standards procurement; comms/prepaid/BIS-vs-IEC/RFP.
- Python 3.13 rerun on owner PC → RD-011B sign-off; RD-012/G0 separate.
- Resume 3-hourly job (paused 2026-12-21) — only on explicit instruction.

## Stop conditions
Budget exhaustion, gate reached, or evidence contradicting a headline
claim → stop, report PASS/FAIL/BLOCKED with numbers, await owner.
No push, production, compliance, silicon or tapeout claim without owner.
