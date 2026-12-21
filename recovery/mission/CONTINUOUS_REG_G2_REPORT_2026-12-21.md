# REG recentring — G1 clarified PASS W120, G2 FAIL, MC not spent (2026-12-21)
**Verdict FAIL (G2 deterministic) / CONDITIONAL research; OWNER_APPROVAL_REQUIRED. Adoption HOLD, F5 preferred, candB fallback. Ledger 116/248 (34 prior +4 corrected +64 Phase2 +14 Phase3); Phase4 MC 120 NOT spent per G2 stop rule; remaining budget expires pending owner disposition. AZ60/blind18 unapproved. fnoicor=1/20mV FAIL retained.**
Owner disposition 23:25 IST executed: G1 sat scope clarified, W120 corrected evidence accepted, 4 corrected SC rerun, Phase2/3, acceptance unchanged.
## G1 clarified PASS
Sat>0 gated nominal tt/ss/ff VDD3.3 OP rows only; ss+V3.0 follower sat -239mV reported not gated (out held 1.65V>VDD/2=1.5V, PMOS mirror stack headroom, same F5/candB, independent nb). W120 SC tt/ss/ff/ff+V3.6 =10.3/10.1/9.8/11.1uV, ss+V3.0 corrected 412.4uV <=450 binding, PM min 28.57deg, nominal sat min +54.8mV. Original as-written G1 FAIL preserved.
## Phase2 (64) key rows
PASS: Int2 resid -55..-72uV; PM all >=28.5deg; SNDR f0 87.89/87.44/88.32dB tt/ss/ff, f1 78.83/78.26/79.39 FAIL, 20mV ~67.9 FAIL; power tt 0.5148mW <=0.5323; area W120 5347um2 <=5400; tol mirror +-10% SC max 450.6uV <=500 (margin target 450 missed by 0.6); comparator decisions correct tt/ss/ff; afe3 worst sat all6 >0 every row (min +80mV ss+V3.0); PSRR out tt 109/98/58dB @100/10k/1M; bias noise ~67/66uV.
**FAIL retained:** SC ss+V3.0+T-40 **637.2uV >500** (nb 1.897V cold ss over-tracking; ss+T-40 sat -41.5mV, SC 24.8uV pass at 3.3V). Other SC 2a max 140.9uV. nb spread afe3 temp rows 37.8-75.4mV >5mV acceptance (controls F5/candB also 35-48mV nominal — chV bandgap-fed tracking, contract wording/scope issue, not REG-specific); ff+V3.6 spread 8.1mV. Startup 1us ramp chV nb overshoot 380-456mV >50mV (other five 16-36mV, finals in-window, no latch); 100us/10ms overshoot <0.4mV.
## Phase3 controls (14)
candB SC ss+V3.0 223.4uV, ss+T-40 142.1; F5 ss+T-40 11.0; candB R+20% ff+V3.6 795.1 FAIL; candB AC ff+V3.6 PM39.07; noise f1 F5 78.26/79.38 candB 78.15/79.32 FAIL. No ss+V3+T-40 control row in budget — attribution of 637uV row to REG cold over-tracking is mechanism-consistent (nb1.897V) but identical-condition control missing, stated honestly.
## Disposition options owner
(a) accept REG W120 conditional with cold-low-VDD FAIL + startup/nb-spread scope disposition, MC separately approved; (b) new bounded campaign W>120/servo/cold-compensation; (c) stop REG, F5 preferred resistor risk / candB fallback. No adoption/signoff claim.
PPA die3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718 CPA unknown.
