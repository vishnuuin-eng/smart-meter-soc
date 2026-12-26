# Mission 092 — BGR/POR fix per owner guidance
2026-12-26, GF180 3.3V, schematic only, layout gated, no push, production HOLD, ≤105C. POR42 NOT executed.
Owner guidance adapted: rail is 3.3V (not 1.8V), hot gate 105C (not 125C).
Failures retired: 1 schematic-level candidate (raw nb overshoot, in-deck; adoption/MC/PEX owed). BG NOT closed / NOT_QUALIFIED overall.

## A. FF-40 headroom + raw startup overshoot — mission092_headroom_startup/REPORT.md
- Headroom [M]: ff-40 core NOT squeezed at 3.3V (nt1=Vbe 0.819V, cascode margin 1488mV, mirror Vov130mV). Tight device is servo spc2 (44-102mV all corners). Wider mirrors REJECTED (spc2 triode -27mV). Low-VDD limit ss-40 bias gens: 3.0V mc9/snc triode yet vref ok — no VDDmin<3.0 claim.
- Bleed [M]: seeds ~0nA final, st 0.039-0.082V, no ff-40 re-trigger. Detector standing 1.25-2.56uA.
- Root cause raw nb [M]: pg seed pulls pg 2.448->2.15V past final before servo reacts, Idd surge ~850uA, nb->1.92V; 2-diode clamp off at that pg (clamp widening rejected).
- Candidate bg092_cand: 3Mohm ppoly series throttle in pg seed + arm seeds 500u->125u + 1pF MIM on nb. Raw nb max +31.2mV (gate <=50) over 13/13 start decks ff-40/ss-40/tt27 ramps1-5000us, vs base +428mV. OP/vref/Idd identical 091, vref peak <=+0.5mV, slower start settle 53-91us r1. Detector releases vref~0.72-0.79V (owner 0.6-0.7x approx), no hysteresis, one benign ss-40 chatter.
- Owed: mismatch/global tran MC, 3.6V/supply-impedance tran, detector hysteresis, spc2 margin, chopped port, PEX, owner adoption.

## B. Const -10mV recentre audit — mission092_recentre/REPORT.md
- Servo systematic offset NOT cause (nt1-nt2 <=1.5uV 27C, contribution <=0.015mV). Base current does NOT drop through R1/R2 (bases vss, KCL exact); beta low 0.89-2.62 but matched, error ~-0.12mV. Base-current cancellation misdirected.
- Residual is corner spread ss-ff 8.56mV (Veb3 + Ie3.R2). Seed2 TC-boost is dominant designed non-ideality, do not fix.
- R2/R1 ratio recentre REJECTED: slope shifts -30uV/K (not zero-TC preserving), joint retrim pushes const codes ~160-168 saturation returns. DAC recentre orthogonal (slope +1.12uV/K).
- W9 near-optimal; W8.5 candidate (-1.54mV further) carry into larger-n+global MC, keep W9 fallback, no freeze change on n=6.

## C. Chopped MC — mission092_chopped/REPORT.md
- Decision: DROP chopping for offset; keep only if flicker evidence forces it.
- Decomposition n=32 tt27: outside-chopper sigma 8.58mV = 90.5% variance, amp 2.77mV. Chopping 9.24->8.58mV only; paired tran n=16 sigma 8.79 vs 8.71 no benefit, ripple 1.82/3.23mVpp, injection residual -0.671mV.
- 091 n=6 sigma~5.7 was small-sample underestimate. Trim range must recheck vs sigma8.6 (3sigma~25.7mV).
- If chop kept: chopw1u + 220pF load ripple <=0.75mVpp. Half-dummies and 20ns non-overlap REJECTED. DEM poor value static.
- Owed: chopped vs unchopped flicker/noise fnoicor policy, outside-term drift.

## Next one-by-one
Adopt bg092_cand? + tran MC, W8.5 larger-n/global trim MC vs sigma8.6 trim range, spc2 margin, brownout comparator, flicker decision chop drop/keep. Layout only after schematic pass.
