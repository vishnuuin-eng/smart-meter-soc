# Mission 041 — CONDITIONAL_PASS, production HOLD
Schematic: provisional pick I_merge_GH tail24/L1 in8/L2 fold8/L6 ncasc6/L3 pmir6/L2 pcas8/L2, 2710um2, IDD0.132-0.138mA, gain104.8-118.1, UGB8.46ss105/9.40ff105 PASS pref, PM38.9-48.9, sat+134/+68mV, noise ss3.93uV, D nominal intact, trim MC pending mandatory.
Root causes: ss0.1% settle/CMRR-DC = CM>1.74V triode static error; UGB=nd pole pcas/ncasc; noise/SC/20mV sampled aliasing, PGAx8 same-OTA est67.5dB no close.
Physical (040 core): GDS 142.5x153.5=21874um2 core only, F3 fit NOT proven (+46%); fill DRC0, LVS pass augmented / fail vs040 dummy+NCASC bulk; PEX720fF ND1C/2C~20fF; post-layout ss105 gain115.1 UGB6.39 PM35.1, settle1% pass, 0.1% fail retained.
Retained FAIL: 20mV, SC-pin noise, ss0.1% to2.05V, CMRR-DC full-range, PSRR@fchop<60, F3 area, trim MC for I, chop/trim/bias layout, RC PEX.
AEIC rules: nd-pole UGB (pcas cap+ncasc gm), CM-range static settle, sampled-noise aliasing bound; holdout = candidates B-I ranking + 034 vs041 PEX.
