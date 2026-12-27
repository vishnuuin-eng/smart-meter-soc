# Mission107 AFE PVT/MC integrated chain
2026-12-27 GF180 3.3V schematic only, NO push, production HOLD, layout gated, <=105C gates. AFE NOT closed, 0 fully qualified. Failures retired: 0 fully; new findings retained below. No spec relaxed.

## PVT [M] (pvt/PVT_REPORT.md)
60 decks+1 diagnostic rc=0, 15 conditions (tt/ss/ff x -40/27/105 @3.3V + 3.0/3.6V subset), anchors exact.
- PGA096: gain -0.505..+0.601% (gate +-2%), asym max 0.199% (gate 0.5%), ripple <=29.75mVpp, Idd 0.365-0.396mA. 15/15 PASS. Oxide bound 3.718V @ss105/3.6 retained.
- LDO098: vout 2.492028-2.492799V 15/15, Iq 523-540uA. NEW: PSRRmin cold/low-V 28.29dB ff-40/3.0, 28.38 ss-40/3.3 (098 paired min 30.67; 30.7 was result not formal gate). PSRR@819.2kHz 32.13-51.30dB. If >=30dB gate adopted, cold/low-V FAILS - owner gate decision.
- BG x4 NOT rerun PVT; 106 SNDR20 85.17-85.36dB stands.

## System MC [E from M inputs] (mc/MC_REPORT.md)
n=20000/scenario Gaussian fits to measured distributions, correlations ignored.
- tt27: SNDR20 86.39+-0.09dB yield100%, fold 0.336uV 100%, joint excl uncal-energy 100%.
- ss105: SNDR20 85.25+-0.16dB yield 93.7%, fold yield 92.4% (tail), joint excl uncal-energy 92.4%.
- Energy uncal centre +0.573% tt / +1.168% ss vs 0.5% provisional: calibration-centre limited, cal residual owed (not circuit yield claim).
- Binding risks: PGA fold tail ss105, BG noise MC spread unmeasured (assumed CV10% -> SNDR yield 81.1%), LDO latch 2/80=2.5%, BG ff trim 31/32 retained, comparator vos tail.

## Verdict / next
Integrated chain passes PVT nominal gates except PSRR-gate question; MC yield ss105 ~92-94% schematic [E], not production yield. Next: PSRR gate decision + LDO comp slice if >=30dB; DAC flicker lever for BG margin; fold tail; then layout. Mission107 staged local, push only on owner instruction.
PPA: PGA 0.365-0.396mA, LDO Iq ~0.53mA, BGx4 499uA (105) - AFE power dominated BGx4+LDO.
