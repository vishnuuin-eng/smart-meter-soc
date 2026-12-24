# Mission 044 — CONDITIONAL_PASS, production HOLD (owner suggested path executed)
Owner decisions applied: CM<=1.70V freeze keep PMOS OTA; keepout restated >=18.7k um2/OTA no CAP overlay; dedicated chopped PGAx8.
Schematic 226 decks: CT cap-feedback PGA FAILS as drawn (charge pumping, servo infeasible); working resistive R1=2k/Rf=16k/Cfb47p+Cmid10p chopped PGA gain 7.9997-7.9998 @500Hz all corners -40/+105, BW170-187kHz, IDD0.329-0.331mA. Noise ESTIMATE (not tran-noise) ss105 LPF50k 0.588uVrms SNDR20 est 87.6dB, corners 87.6-93.0; no-LPF hot FAIL, BW limiting mandatory. Ripple 17-64mVpp pre-LPF NOT_QUALIFIED, ff-40 dynamic gain -4.0%.
PSRR@fchop: bias-RC falsified; in10 ss105 56.6dB PM34.7 but ss-40 PM24.8 FAIL; no variant >=60dB PM>=35 ss; PSRR ss FAIL retained, in10 not adopted.
Hot-cal trim MC bulk=vss PASS n=11: ff158.8/226.2, ss117.5/327.4 uV vs500; untrimmed FAIL retained.
Physical: aux drawn 153.7x121.6=18690um2 no overlay, trim31/31 steer93/93 bias pfet44/44; DRC 7 density-only zero geometry; LVS core PASS, aux FAIL expected unrouted/no frozen aux schematic. Bias resistors + Cnb10pF do NOT fit 18.7k (shared/external/redesign decision). RC PEX BLOCKED Magic extresist, analytic 33-49ohm negligible. Post-layout cap-PEX ss105 107.26dB/7.846MHz/PM37.3 CM1.65.
Retained FAIL: ripple/dynamic gain, PSRR ss, bias-R/Cnb fit, aux routing/LVS, RC PEX, tran-noise, PGA MC, LPF implementation.
Next: ripple reduction/sync sampling + LPF design, bias-R/Cnb sharing decision, aux routing+LVS, PGA MC/tran-noise.
