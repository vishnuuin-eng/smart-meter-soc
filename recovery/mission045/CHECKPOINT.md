# Mission 045 — schematic closure CONDITIONAL_PASS, production HOLD
Owner: close schematic first, all agents, web/implement.
PGA: ripple closes RC LPF50k (0.31-0.37mVpp, noise est 0.602uV/87.4dB ss105) or SC 2-sample+Rser (held ripple 0.1-0.2uVpp, noise est 85.8dB ss105); sync-sampling alone falsified. Dynamic gain chop edge-rate first-order, cal residual <=0.91% 1pt. MC offset sigma_in 144-161uV untrimmed FAIL ss-40, system offset cal mandatory. Tran-noise kT/C validated.
PSRR: candidate in m14/L1.1 TGw6 branchw9 ccnd2p+2k, shared bias 3ch: PSRR@fchop 60.1 ss105/61.4 ss-40dB PM42.4/36.3, thin margin. D cost -1107uV ss105 switch injection, trim MC rerun mandatory.
Bias fit: shared gen, R footprint 36.5-49.2k->2.8-4.4k um2, Cnb10p->1p, Rnb eliminated diode stack, shared passives 3.3-4.9k once/chip outside keepout.
Retained: PGA architecture pick, offset cal, D trim MC candidate, ADC referral, layout/PEX, real bias gen.
